/*
    SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

#include "x11_integration_test.h"

#include "configsync.h"
#include "x11_client.h"

#include <KConfigGroup>
#include <KSharedConfig>

#include <QDBusReply>
#include <QElapsedTimer>
#include <QFile>
#include <QRegularExpression>
#include <QSaveFile>
#include <QTest>

// Waits for the window to reach a geometry, recording every geometry it passes
// through on the way, so that a failure says what was seen rather than only
// that a wait ran out.
//
// Not QTRY_*, and for a measured reason: its verdict counts 50 ms steps, not
// time, and a condition that holds at one step and fails at the next is not
// told apart from one that never held. Three hosted failures reported "the
// requested timeout (30000 ms) was too short, 33050 ms would have been
// sufficient" and were read as a slow machine; the same verdict, reproduced
// on 2026-09-21 in a run whose whole suite took 63 s, came from a window that
// changed size twice within 35 ms and settled 3.1 s later. Polling every
// 10 ms keeps such a transient in the record.
static bool waitForGeometry(const X11Client &client, const QRect &expected, QString *seen)
{
    QElapsedTimer clock;
    clock.start();
    QRect last;
    while (true) {
        const QRect now = client.geometry();
        if (now != last) {
            seen->append(QStringLiteral("%1 ms: %2\n").arg(clock.elapsed()).arg(QDebug::toString(now)));
            last = now;
        }
        if (now == expected) {
            return true;
        }
        if (clock.elapsed() >= 30000) {
            return false;
        }
        QTest::qWait(10);
    }
}

// What was wanted, what was seen and when, and what the effect thought: the
// effect publishes its reasons in the status the settings page reads, and a
// failure that does not carry them has to be guessed at.
#define UPSCALE_TRY_GEOMETRY(client, expected)                                                                        \
    do {                                                                                                              \
        QString seen;                                                                                                 \
        QVERIFY2(waitForGeometry((client), (expected), &seen),                                                        \
                 qPrintable(QStringLiteral("wanted %1, saw\n%2%3").arg(QDebug::toString(expected), seen, status()))); \
    } while (false)

QString UpscaleX11IntegrationTest::status()
{
    const QDBusReply<QString> reply = m_effects.call(QStringLiteral("supportInformation"), QStringLiteral("upscale_test_driver"));
    return reply.isValid() ? reply.value() : reply.error().message();
}

int UpscaleX11IntegrationTest::judgements()
{
    static const QRegularExpression count(QStringLiteral("x11Judgements: (\\d+)"));
    return count.match(status()).captured(1).toInt();
}

// The window under test is claimed by the catalogue entry init() writes while
// @p enabled, so the global profile's own participation does not decide
// whether it acts. Switching the entry off is how a case stops the requests:
// the effect then acts on the window no more, which is the same condition the
// request path tests, and the case's own edits to the entry stay as they are.
// The entry states no resolution, so the global one each case sets reaches it.
void UpscaleX11IntegrationTest::configure(bool enabled, Stored resolution)
{
    const KSharedConfig::Ptr catalogue = KSharedConfig::openConfig(QStringLiteral("kwinupscalerc"));
    catalogue->reparseConfiguration();
    KConfigGroup entry(catalogue, QStringLiteral("Application-test"));
    entry.writeEntry("Enabled", enabled);
    KWin::upscaleSyncConfig(entry);
    KConfigGroup group(KSharedConfig::openConfig(QStringLiteral("kwinrc")), QStringLiteral("Effect-upscale"));
    group.writeEntry("Osd", false);
    group.writeEntry("Resolution", int(resolution));
    group.writeEntry("MinimumPixels", 1920 * 1080);
    KWin::upscaleSyncConfig(group);
    const QDBusMessage reply = m_effects.call(QStringLiteral("reconfigureEffect"), QStringLiteral("upscale_test_driver"));
    QVERIFY(reply.type() != QDBusMessage::ErrorMessage);
}

void UpscaleX11IntegrationTest::init()
{
    QTRY_VERIFY(m_effects.isValid());
    QFile catalogue(QString::fromLocal8Bit(qgetenv("XDG_CONFIG_HOME")) + QStringLiteral("/kwinupscalerc"));
    QVERIFY(catalogue.open(QIODevice::WriteOnly | QIODevice::Truncate));
    // Measured for both X11 presentations the cases below drive, and stating
    // no resolution of its own: a resolution here would pin this game and the
    // global value each case sets would never reach it.
    QVERIFY(catalogue.write("[Application-test]\nName=X11 test\nWindowClass=upscale-x11-test\n"
                            "X11ConnectionExecutable=upscale-x11-test\n"
                            "MethodX11FullScreen=X11Resize\nMethodX11Borderless=X11Resize\n")
            > 0);
    catalogue.close();
    KSharedConfig::openConfig(QStringLiteral("kwinupscalerc"))->reparseConfiguration();
    const QDBusReply<bool> loaded = m_effects.call(QStringLiteral("loadEffect"), QStringLiteral("upscale_test_driver"));
    QVERIFY(loaded.isValid() && loaded.value());
    configure(false);
}

void UpscaleX11IntegrationTest::cleanup()
{
    m_effects.call(QStringLiteral("unloadEffect"), QStringLiteral("upscale_test_driver"));
}

void UpscaleX11IntegrationTest::lifecycle_data()
{
    QTest::addColumn<int>("output");
    QTest::addColumn<bool>("fullscreen");
    QTest::newRow("primary-fullscreen") << 0 << true;
    QTest::newRow("secondary-fullscreen") << 1 << true;
    QTest::newRow("primary-borderless") << 0 << false;
    QTest::newRow("secondary-borderless") << 1 << false;
}

void UpscaleX11IntegrationTest::lifecycle()
{
    QFETCH(int, output);
    QFETCH(bool, fullscreen);
    const QSize native(3840, 2160);
    const QPoint position(output * native.width(), 0);
    X11Client target;
    QVERIFY(target.show(QByteArrayLiteral("upscale-x11-test"), QRect(position, native), fullscreen));
    if (fullscreen) {
        QTRY_VERIFY_WITH_TIMEOUT(target.isFullscreen(), 10000);
    }
    // Bounded like every other wait here: each one is a round trip through
    // KWin, Xwayland and the client, and an instrumented build makes those
    // slower without making them wrong.
    UPSCALE_TRY_GEOMETRY(target, QRect(position, native));
    int judged = judgements();
    configure(true);
    UPSCALE_TRY_GEOMETRY(target, QRect(position, QSize(1920, 1080)));
    QTRY_VERIFY2(status().contains(QStringLiteral("Supplied input: 1920 × 1080")), qPrintable(status()));
    QTRY_VERIFY2(status().contains(QStringLiteral("Destination: 3840 × 2160")), qPrintable(status()));
    // Until validation has judged the request: a transient small window does
    // not prove an accepted buffer with a full-output presentation.
    UPSCALE_TRY_JUDGED(judged, 1);
    QCOMPARE(target.geometry(), QRect(position, QSize(1920, 1080)));
    QVERIFY2(!status().contains(QStringLiteral("did not supply")), qPrintable(status()));
    X11Client other;
    const QRect otherGeometry(QPoint((1 - output) * native.width(), 0), native);
    QVERIFY(other.show(QByteArrayLiteral("unrelated-x11-test"), otherGeometry));
    // The initial unmanaged geometry can already match. Wait for KWin to
    // acknowledge fullscreen before checking the final monitor placement.
    QTRY_VERIFY_WITH_TIMEOUT(other.isFullscreen(), 10000);
    QTRY_COMPARE(other.geometry(), otherGeometry);
    // The client's own resize is refused while the request stands, and the
    // refusal is answered: the effect tells the client the size it really
    // has, as ICCCM 4.1.5 asks of a window manager. The comparison waits for
    // that answer, because a fixed delay only checked how fast KWin read the
    // request: whenever it had not read it yet, the comparison passed on a
    // window nothing had touched, and the request then reached KWin after
    // the reconfiguration below had handed the window back. Measured on
    // 2026-09-21 on KWin 6.6.6: KWin answered such a late request with the
    // client geometry it had last configured, 1920 x 1080, and this client
    // selected that mode again and kept it.
    const int answered = target.configureNotifies();
    target.resize(QSize(1600, 900));
    QTRY_VERIFY_WITH_TIMEOUT(target.configureNotifies() > answered, 30000);
    QCOMPARE(target.geometry(), QRect(position, QSize(1920, 1080)));
    QCOMPARE(other.geometry(), otherGeometry);
    judged = judgements();
    configure(true, Stored::Quality);
    // Changing the resolution releases the window and asks the client for
    // another size. Until 2026-09-21 that request was undone on KWin 6.6 by the
    // client's withdrawal of its previous mode reaching KWin after the
    // request, and only the validation's retry held - 8.3 s measured against
    // the 5000 ms default. The effect now waits for the withdrawal before it
    // asks, so this is a round trip again; the bound stays generous because a
    // generous bound costs a passing run nothing.
    UPSCALE_TRY_GEOMETRY(target, QRect(position, QSize(2560, 1440)));
    UPSCALE_TRY_JUDGED(judged, 1);
    QCOMPARE(target.geometry(), QRect(position, QSize(2560, 1440)));
    QCOMPARE(other.geometry(), otherGeometry);
    configure(false);
    // Every wait in this case is really a wait for a round trip through KWin,
    // Xwayland and the client, and how long that takes is a property of the
    // machine rather than of this plugin. Observed on master's coverage job,
    // 2026-09-19: this restore missed the 5000 ms default by 50 ms, and
    // QtTest said so - the instrumented build makes each trip slower while
    // measuring nothing about it. A generous bound costs a passing run
    // nothing, because QTRY returns as soon as the condition holds.
    UPSCALE_TRY_GEOMETRY(target, QRect(position, native));
    configure(true);
    UPSCALE_TRY_GEOMETRY(target, QRect(position, QSize(1920, 1080)));
    m_effects.call(QStringLiteral("unloadEffect"), QStringLiteral("upscale_test_driver"));
    QTRY_COMPARE(target.geometry(), QRect(position, native));
    QCOMPARE(other.geometry(), otherGeometry);
    configure(false);
    const QDBusReply<bool> reloaded = m_effects.call(QStringLiteral("loadEffect"), QStringLiteral("upscale_test_driver"));
    QVERIFY(reloaded.isValid() && reloaded.value());
    // A hundred milliseconds was a guess about how long a freshly loaded
    // effect takes to look at the windows it finds, and on a slower machine
    // it is not long enough to distinguish "left alone" from "not yet
    // touched". Observed on Ubuntu 26.04 / KWin 6.6.6 on 2026-09-20, on both
    // architectures: the window comes back at the size that was requested
    // before the unload, although resolution control is off in the
    // configuration this effect has just read. Either something acts while
    // disabled or KWin re-applies Xwayland's emulated mode, and the effect's
    // own status names which - so the status is what a failure reports.
    // What holds here is eventual, not immediate. Observed on the nightly's
    // resolute job, 2026-09-20, with the effect's own status attached to the
    // failure: a second after the reload the window is still at the size the
    // previous request left it, and the effect - which is loaded, with
    // resolution control off - is upscaling that buffer, because upscaling a
    // small buffer is its other job and not something control governs. The
    // window returns to its native size after that, well inside this bound
    // here and on the slower machine alike. Requiring it within a fixed wait
    // was requiring the transient to be over, which is a property of the
    // machine rather than of the effect.
    QTRY_VERIFY2_WITH_TIMEOUT(target.geometry() == QRect(position, native), qPrintable(status()), 30000);
}

void UpscaleX11IntegrationTest::presentsWithoutEmulation()
{
    X11Client target(false);
    const QRect native(0, 0, 3840, 2160);
    QVERIFY(target.show(QByteArrayLiteral("upscale-x11-test"), native));
    QTRY_VERIFY_WITH_TIMEOUT(target.isFullscreen(), 10000);
    QTRY_COMPARE(target.geometry(), native);
    const int judged = judgements();
    configure(true);
    // The client accepts the window and supplies the buffer but never asks
    // Xwayland for a mode, which is what Left 4 Dead 2 does. The effect then
    // presents the buffer across the output itself: the window keeps its
    // size past negotiation, the buffer is captured, and status says who is
    // presenting it.
    QTRY_COMPARE(target.geometry().size(), QSize(1920, 1080));
    UPSCALE_TRY_JUDGED(judged, 1);
    QCOMPARE(target.geometry().size(), QSize(1920, 1080));
    QVERIFY2(!status().contains(QStringLiteral("request failed")), qPrintable(status()));
    QVERIFY2(status().contains(QStringLiteral("presented by this effect")), qPrintable(status()));
    QVERIFY2(status().contains(QStringLiteral("Supplied input: 1920 × 1080")), qPrintable(status()));
    QVERIFY2(status().contains(QStringLiteral("Destination: 3840 × 2160")), qPrintable(status()));
    QTRY_VERIFY2(status().contains(QStringLiteral("captured: upscale-x11-test")), qPrintable(status()));
    // Moving from the area claimed by the effect back into KWin's own hit
    // region must deliver that first motion too. Re-entering the same surface
    // can suppress both enter and motion while changing the seat's position.
    movePointer(QPoint(3000, 1800));
    QTRY_COMPARE(target.lastMotion(), QPoint(1500, 900));
    movePointer(QPoint(240, 240));
    QTRY_COMPARE(target.lastMotion(), QPoint(120, 120));
    // Input follows the picture: a pointer at the middle of the output has to
    // arrive at the middle of the half-size window, not outside it. Nothing
    // is asserted before the compositor has answered, because a stale last
    // motion would pass the wrong assertion.
    movePointer(QPoint(1920, 1080));
    QTRY_COMPARE(target.lastMotion(), QPoint(960, 540));
    // Also beyond the client's own window, which its input region ends at: the
    // whole output is the window's while the effect presents it there.
    movePointer(QPoint(3000, 1800));
    QTRY_COMPARE(target.lastMotion(), QPoint(1500, 900));
    // Releasing the window hands KWin's own mapping back at once, without a
    // focus or geometry change to prompt it.
    configure(false);
    QTRY_COMPARE(target.geometry(), native);
    QVERIFY(!status().contains(QStringLiteral("as its X11 window size")));
    movePointer(QPoint(1930, 1090));
    QTRY_COMPARE(target.lastMotion(), QPoint(1930, 1090));
    // Nothing starts a fresh negotiation on its own after the request is
    // released: the client's own resize must not put the effect back to work.
    target.resize(QSize(1600, 900));
    // Bounded, not awaited: KWin answers a resize it refuses with nothing, so
    // there is no event that says it has read this one. Once it has, nothing
    // is in flight either.
    QTest::qWait(500);
    UPSCALE_TRY_SETTLED();
    QCOMPARE(target.geometry(), native);
}

QPoint UpscaleX11IntegrationTest::logical(const QPoint &device)
{
    const int scale = qMax(1, qgetenv("UPSCALE_TEST_OUTPUT_SCALE").toInt());
    return device / scale;
}

void UpscaleX11IntegrationTest::movePointer(const QPoint &position)
{
    // Read and removed by the test driver inside the compositor; see there.
    // It polls, so the request has to appear whole: a truncated file it reads
    // mid-write parses as too few fields, and it removes the file regardless,
    // losing the motion. QSaveFile publishes it by rename instead.
    const QString path = QString::fromLocal8Bit(qgetenv("XDG_RUNTIME_DIR")) + QStringLiteral("/upscale-test-pointer");
    QSaveFile request(path);
    QVERIFY(request.open(QIODevice::WriteOnly));
    QVERIFY(request.write(QByteArray::number(position.x()) + ' ' + QByteArray::number(position.y())) > 0);
    QVERIFY(request.commit());
    // Taken before the next one replaces it: a case that waits for motion the
    // X server already gave the window, crossing into it as it mapped under
    // the pointer, would otherwise move on and overwrite this one unread.
    QTRY_VERIFY(!QFile::exists(path));
}

void UpscaleX11IntegrationTest::expiresDepartedClientRefusal()
{
    const QRect native(0, 0, 3840, 2160);
    configure(true);
    // A client that keeps replacing its window is what the negotiation budget
    // exists for, and the budget only works if it survives the replacement:
    // a client could otherwise evade it by recreating its XID. Six windows
    // spend it; the seventh is told so and keeps its own size.
    for (int spent = 0; spent < 6; ++spent) {
        X11Client target;
        QVERIFY(target.show(QByteArrayLiteral("upscale-x11-test"), native));
        QTRY_VERIFY_WITH_TIMEOUT(target.isFullscreen(), 10000);
        QTRY_COMPARE(target.geometry().size(), QSize(1920, 1080));
    }
    {
        X11Client refused;
        QVERIFY(refused.show(QByteArrayLiteral("upscale-x11-test"), native));
        QTRY_VERIFY_WITH_TIMEOUT(refused.isFullscreen(), 10000);
        QTRY_VERIFY2(status().contains(QStringLiteral("repeatedly replaced its window")), qPrintable(status()));
        QCOMPARE(refused.geometry(), native);
        // A refusal belongs to this output as well as the profile and PID.
        // The same process can still negotiate on another output.
        X11Client independent;
        QVERIFY(independent.show(QByteArrayLiteral("upscale-x11-test"), QRect(3840, 0, 3840, 2160)));
        QTRY_VERIFY_WITH_TIMEOUT(independent.isFullscreen(), 10000);
        QTRY_COMPARE(independent.geometry(), QRect(3840, 0, 1920, 1080));
        QCOMPARE(refused.geometry(), native);
    }
    // The departed windows' negotiations, their refusal among them, expire
    // once their grace has passed.
    QTRY_VERIFY2_WITH_TIMEOUT(status().contains(QStringLiteral("x11Negotiations=0 ")), qPrintable(status()), 30000);
    // All connections belong to this test process: the same PID/profile/output
    // now represents a later launch, without reconfiguring the plugin.
    X11Client relaunched;
    QVERIFY(relaunched.show(QByteArrayLiteral("upscale-x11-test"), native));
    QTRY_VERIFY_WITH_TIMEOUT(relaunched.isFullscreen(), 10000);
    QTRY_COMPARE(relaunched.geometry().size(), QSize(1920, 1080));
    QVERIFY2(!status().contains(QStringLiteral("repeatedly replaced")), qPrintable(status()));
}

void UpscaleX11IntegrationTest::asksTheNearestListedMode()
{
    X11Client target;
    const QRect native(0, 0, 3840, 2160);
    QVERIFY(target.show(QByteArrayLiteral("upscale-x11-test"), native));
    QTRY_VERIFY_WITH_TIMEOUT(target.isFullscreen(), 10000);
    QTRY_COMPARE(target.geometry(), native);
    configure(true, Stored::Balanced); // Balanced is 2259 × 1271, which this output does not list.
    QTRY_COMPARE(target.geometry().size(), QSize(2048, 1152));
    QVERIFY2(status().contains(QStringLiteral("the listed mode nearest to 2259 × 1271")), qPrintable(status()));
    configure(true);
    QTRY_COMPARE(target.geometry().size(), QSize(1920, 1080));
}

// SFML recreates its window for an emulated mode before entering fullscreen.
// Even a transient native configure reaches its event queue and can make it
// recreate the window again; the final geometry alone misses that loop.
void UpscaleX11IntegrationTest::preservesModeOnFullscreenEntry_data()
{
    QTest::addColumn<QSize>("initial");
    QTest::newRow("already-selected-mode") << QSize(1920, 1080);
    QTest::newRow("initial-fullscreen-request") << QSize(1024, 768);
}

void UpscaleX11IntegrationTest::preservesModeOnFullscreenEntry()
{
    QFETCH(QSize, initial);
    X11Client target(false);
    const QSize reduced(1920, 1080);
    QVERIFY(target.show(QByteArrayLiteral("upscale-x11-test"), QRect(QPoint(0, 0), initial), false));
    QTRY_COMPARE(target.geometry().size(), initial);
    QVERIFY(target.mode(initial));
    configure(true);
    const qsizetype before = target.configuredSizes().size();
    target.fullscreen(true);
    QTRY_VERIFY(target.isFullscreen());
    QTRY_VERIFY2(status().contains(QStringLiteral("as its X11 window size")), qPrintable(status()));
    // Every configure KWin sends for this entry has been sent once the effect
    // has nothing in flight, and has arrived once the client has synced.
    UPSCALE_TRY_SETTLED();
    target.sync();
    const QList<QSize> received = target.configuredSizes().sliced(before);
    QVERIFY2(!received.contains(QSize(3840, 2160)), qPrintable(QDebug::toString(received)));
    QCOMPARE(target.geometry().size(), reduced);
}

void UpscaleX11IntegrationTest::repeatedFullscreenTransitions()
{
    X11Client target;
    const QSize reduced(1920, 1080);
    QVERIFY(target.show(QByteArrayLiteral("upscale-x11-test"), QRect(QPoint(0, 0), reduced), false));
    QTRY_COMPARE_WITH_TIMEOUT(target.geometry().size(), reduced, 30000);
    QVERIFY(target.mode(reduced));
    configure(true);
    // A new emulated-mode window can request fullscreen while its logical
    // frame is still small. The blocked native configure must not prevent
    // KWin from updating that logical frame to cover the output.
    for (int transition = 0; transition < 8; ++transition) {
        // Bounded like the other round trips here, and for a sharper reason:
        // each of these waits on the client having committed a buffer, and
        // the nightly's arm64 runner presents at 4.5 frames a second - 3.1
        // seconds for one frame, against a validation window of three. The
        // 5 s default was not a bound on the negotiation, it was a bet that
        // the machine draws often.
        target.fullscreen(true);
        QTRY_VERIFY_WITH_TIMEOUT(target.isFullscreen(), 30000);
        QTRY_VERIFY2_WITH_TIMEOUT(status().contains(QStringLiteral("as its X11 window size")), qPrintable(status()), 30000);
        QTRY_VERIFY2_WITH_TIMEOUT(status().contains(QStringLiteral("QSize(1920, 1080) QSizeF(3840, 2160)")), qPrintable(status()), 30000);
        QTRY_VERIFY2_WITH_TIMEOUT(status().contains(QStringLiteral("frame QRectF(0,0 3840x2160)")), qPrintable(status()), 30000);
        QTRY_COMPARE_WITH_TIMEOUT(target.geometry().size(), reduced, 30000);
        target.fullscreen(false);
        // The same bound as the waits above, and for the same reason. Left at
        // the 5 s default this one decided the next iteration: leaving
        // fullscreen is a round trip too, and when it had not finished the
        // loop asked a still-fullscreen window for a reduced buffer and failed
        // on the size check three lines up rather than here.
        QTRY_VERIFY_WITH_TIMEOUT(!target.isFullscreen(), 30000);
    }
    const int judged = judgements();
    target.fullscreen(true);
    QTRY_VERIFY_WITH_TIMEOUT(target.isFullscreen(), 10000);
    UPSCALE_TRY_JUDGED(judged, 1);
    QVERIFY2(!status().contains(QStringLiteral("did not supply")), qPrintable(status()));
    QVERIFY2(!status().contains(QStringLiteral("repeatedly replaced")), qPrintable(status()));
    QTRY_VERIFY_WITH_TIMEOUT(status().contains(QStringLiteral("captured: upscale-x11-test")), 30000);
}

void UpscaleX11IntegrationTest::respectsPrimaryOutputRestriction()
{
    X11Client target;
    const QRect native(3840, 0, 3840, 2160);
    QVERIFY(target.show(QByteArrayLiteral("upscale-x11-test"), native));
    // Management and fullscreen are asynchronous. Geometry can already match
    // before either, and briefly changes while KWin chooses the output.
    QTRY_VERIFY_WITH_TIMEOUT(target.isFullscreen(), 10000);
    QTRY_COMPARE(target.geometry(), native);
    const KSharedConfig::Ptr catalogue = KSharedConfig::openConfig(QStringLiteral("kwinupscalerc"));
    KConfigGroup group(catalogue, QStringLiteral("Application-test"));
    group.writeEntry("X11PrimaryOutputOnly", true);
    KWin::upscaleSyncConfig(group);
    configure(true);
    QTRY_VERIFY2(status().contains(QStringLiteral("only supports the primary output")), qPrintable(status()));
    QCOMPARE(target.geometry(), native);
}

void UpscaleX11IntegrationTest::retriesADroppedResizeOnce()
{
    KConfigGroup entry(KSharedConfig::openConfig(QStringLiteral("kwinupscalerc")), QStringLiteral("Application-test"));
    entry.writeEntry("X11RequiresEmulatedMode", true);
    KWin::upscaleSyncConfig(entry);
    X11Client target(true, 1);
    QVERIFY(target.show(QByteArrayLiteral("upscale-x11-test"), QRect(0, 0, 3840, 2160)));
    QTRY_VERIFY_WITH_TIMEOUT(target.isFullscreen(), 10000);
    QTRY_COMPARE(target.geometry().size(), QSize(3840, 2160));
    const int judged = judgements();
    configure(true);
    // Judged twice: the dropped request, and the retry that holds.
    UPSCALE_TRY_JUDGED(judged, 2);
    QCOMPARE(target.geometry().size(), QSize(1920, 1080));
    QVERIFY2(!status().contains(QStringLiteral("request failed")), qPrintable(status()));
    QVERIFY2(status().contains(QStringLiteral("Destination: 3840 × 2160")), qPrintable(status()));
    QVERIFY2(status().contains(QStringLiteral("presented by Xwayland's emulated mode")), qPrintable(status()));
}

void UpscaleX11IntegrationTest::independentOutputRules()
{
    const KSharedConfig::Ptr catalogue = KSharedConfig::openConfig(QStringLiteral("kwinupscalerc"));
    KConfigGroup second(catalogue, QStringLiteral("Application-second"));
    second.writeEntry("WindowClass", "second-x11-test");
    second.writeEntry("MethodX11FullScreen", "X11Resize");
    second.writeEntry("Resolution", "Native");
    KWin::upscaleSyncConfig(second);
    X11Client first;
    X11Client other;
    QVERIFY(first.show(QByteArrayLiteral("upscale-x11-test"), QRect(0, 0, 3840, 2160)));
    QVERIFY(other.show(QByteArrayLiteral("second-x11-test"), QRect(3840, 0, 3840, 2160)));
    QTRY_VERIFY_WITH_TIMEOUT(first.isFullscreen(), 10000);
    QTRY_VERIFY_WITH_TIMEOUT(other.isFullscreen(), 10000);
    QTRY_COMPARE(first.geometry().size(), QSize(3840, 2160));
    QTRY_COMPARE(other.geometry().size(), QSize(3840, 2160));
    configure(true); // A profile's own Native is its answer, whatever the global resolution.
    UPSCALE_TRY_SETTLED();
    UPSCALE_TRY_GEOMETRY(first, QRect(0, 0, 1920, 1080));
    QTRY_VERIFY(status().contains(QStringLiteral("captured: upscale-x11-test")));
    QCOMPARE(other.geometry(), QRect(3840, 0, 3840, 2160));

    second.writeEntry("Resolution", "Performance");
    second.writeEntry("MinimumPixels", 3840 * 2160); // Equality bypasses.
    KWin::upscaleSyncConfig(second);
    configure(true);
    // Reconfiguring restores every managed window before applying the rules
    // again, so the window this rule does not concern leaves its reduced mode
    // and returns to it. The request that follows the restore waits for the
    // client to withdraw its previous mode; before it did, KWin 6.6 undid it
    // and only the validation's retry held, measured at about 8.1 s. The first
    // window is already at the reduced size before any of that happens, so
    // its geometry is judged only once the effect has finished: then every
    // request this configuration makes has been sent, and a wrong one for the
    // other window would already be on its way.
    UPSCALE_TRY_SETTLED();
    UPSCALE_TRY_GEOMETRY(first, QRect(0, 0, 1920, 1080));
    other.sync();
    QCOMPARE(other.geometry(), QRect(3840, 0, 3840, 2160));
    QCOMPARE(first.geometry().size(), QSize(1920, 1080));

    second.writeEntry("MinimumPixels", 1920 * 1080);
    KWin::upscaleSyncConfig(second);
    const int judged = judgements();
    configure(true);
    UPSCALE_TRY_SETTLED();
    UPSCALE_TRY_GEOMETRY(other, QRect(3840, 0, 1920, 1080));
    UPSCALE_TRY_GEOMETRY(first, QRect(0, 0, 1920, 1080));
    QTRY_VERIFY2(status().contains(QStringLiteral("captured: upscale-x11-test,second-x11-test"))
                     || status().contains(QStringLiteral("captured: second-x11-test,upscale-x11-test")),
                 qPrintable(status()));
    // One request for each window.
    UPSCALE_TRY_JUDGED(judged, 2);
    QCOMPARE(other.geometry(), QRect(3840, 0, 1920, 1080));
    QCOMPARE(first.geometry().size(), QSize(1920, 1080));

    second.writeEntry("Resolution", "Native");
    KWin::upscaleSyncConfig(second);
    configure(true);
    UPSCALE_TRY_SETTLED();
    UPSCALE_TRY_GEOMETRY(other, QRect(3840, 0, 3840, 2160));
    UPSCALE_TRY_GEOMETRY(first, QRect(0, 0, 1920, 1080));
}

// Gate 1 for an X11 window: the path KWin resolves from the window's PID,
// here this test's own executable. KWin 6.3 takes that PID from the
// _NET_WM_PID the client reports, which is why this window reports one; by 6.6
// KWin asks the X server instead, which knows it from the connection itself.
// Either way the path is the program's, so the entry claims the window while
// it names this program and lets it go once it names another.
//
// Letting go is judged by what the effect says, not by the geometry after it:
// where the window ends up is then KWin's and the client's business. This
// client mirrors every resize into its RandR mode, and on KWin 6.6, which
// sizes an X11 window to its client's emulated mode, it was observed to end
// at the reduced size after the effect had already handed it back.
void UpscaleX11IntegrationTest::matchesTheProgramBehindTheWindow()
{
    const KSharedConfig::Ptr catalogue = KSharedConfig::openConfig(QStringLiteral("kwinupscalerc"));
    KConfigGroup entry(catalogue, QStringLiteral("Application-test"));
    entry.writeEntry("Executable", ".*/upscale_x11_integration_test");
    entry.writeEntry("ExecutableMatch", "RegularExpression");
    KWin::upscaleSyncConfig(entry);
    X11Client target;
    target.reportProcess();
    QVERIFY(target.show(QByteArrayLiteral("upscale-x11-test"), QRect(0, 0, 3840, 2160)));
    QTRY_VERIFY_WITH_TIMEOUT(target.isFullscreen(), 10000);
    QTRY_COMPARE(target.geometry().size(), QSize(3840, 2160));
    configure(true);
    UPSCALE_TRY_SETTLED();
    UPSCALE_TRY_GEOMETRY(target, QRect(0, 0, 1920, 1080));

    entry.writeEntry("Executable", ".*/another_program");
    KWin::upscaleSyncConfig(entry);
    configure(true);
    UPSCALE_TRY_SETTLED();
    QTRY_VERIFY2(status().contains(QStringLiteral("not in the list")), qPrintable(status()));
    QVERIFY2(!status().contains(QStringLiteral("requested from")), qPrintable(status()));
}

// Auto on X11: an entry that states no method for the X11 fullscreen slot has
// nobody's measurement there, which reads as Auto, and on X11 Auto is the
// resize with its validation. The window is already there to be asked, and a
// request that loses coverage is put back.
void UpscaleX11IntegrationTest::autoResizesAnUnmeasuredX11Window()
{
    const KSharedConfig::Ptr catalogue = KSharedConfig::openConfig(QStringLiteral("kwinupscalerc"));
    KConfigGroup entry(catalogue, QStringLiteral("Application-test"));
    entry.deleteEntry("MethodX11FullScreen");
    KWin::upscaleSyncConfig(entry);
    X11Client target;
    QVERIFY(target.show(QByteArrayLiteral("upscale-x11-test"), QRect(0, 0, 3840, 2160)));
    QTRY_VERIFY_WITH_TIMEOUT(target.isFullscreen(), 10000);
    QTRY_COMPARE(target.geometry().size(), QSize(3840, 2160));
    configure(true);
    UPSCALE_TRY_SETTLED();
    UPSCALE_TRY_GEOMETRY(target, QRect(0, 0, 1920, 1080));
    QTRY_VERIFY2(status().contains(QStringLiteral("as its X11 window size")), qPrintable(status()));
}

QTEST_GUILESS_MAIN(UpscaleX11IntegrationTest)
