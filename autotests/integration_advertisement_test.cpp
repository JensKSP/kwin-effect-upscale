/*
    SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

// The advertisement case, apart from the rest of the integration test only
// because together they passed the file size limit. It is a member of the
// same test class and runs in the same session.

#include "integration_test.h"

#include "configsync.h"
#include "game_entry.h"

#include <QDebug>
#include <QScopeGuard>

void UpscaleIntegrationTest::asksApplicationsForASmallerImage()
{
    QTRY_VERIFY(m_effects.isValid());
    const QDBusReply<bool> loaded = m_effects.call(QStringLiteral("loadEffect"), QStringLiteral("upscale_test_driver"));
    QVERIFY(loaded.isValid());

    // Nothing is said while the request is switched off, whatever resolution
    // is preferred. The screen is 128 × 128, so its own mode is what arrives.
    configureResolution(false, true, Stored::Quality);
    {
        WaylandClient untouched;
        QVERIFY(untouched.initialize());
        QCOMPARE(untouched.advertisedMode(), QSize(128, 128));
        QCOMPARE(untouched.advertisedLogicalSize(), QSize(128, 128));
    }

    // Quality is two thirds of the destination, which on this screen is 85.
    configureResolution(true, true, Stored::Quality);
    {
        WaylandClient asked;
        QVERIFY(asked.initialize());
        QCOMPARE(asked.advertisedMode(), QSize(85, 85));
        // And the logical size its xdg_output reports goes with that mode, or
        // a program comparing the two would take the difference for a
        // density, as SDL3 does. It is sent after KWin's own, in the same
        // message as a rule, which the round trip covers where it is not.
        QTRY_COMPARE((asked.roundtrip(), asked.advertisedLogicalSize()), QSize(85, 85));
        // KWin's own size is never applied on its own: SDL 3.2.10 took the two
        // sizes, one after the other, for densities, and divided by a zero on
        // the second.
        QVERIFY2(!asked.appliedLogicalSizes().contains(QSize(128, 128)),
                 qPrintable(QDebug::toString(asked.appliedLogicalSizes())));
        QVERIFY(!asked.appliedLogicalSizes().isEmpty());
        // The refresh rate stays the screen's own: only the size is in
        // question, and frame pacing is not this effect's to change.
        // Nothing asks this client for a scale, because an unscaled screen
        // offers a scale-driven client no whole step below one.
        QCOMPARE(asked.advertisedScale(), 1);
    }

    // A client that was already connected cannot be told anything: it read the
    // display information once, before this. Turning the request off has to
    // hand the screen's own mode back to the clients that were told otherwise,
    // so that the next thing to inspect these resources sees KWin's answer.
    {
        WaylandClient restored;
        QVERIFY(restored.initialize());
        QCOMPARE(restored.advertisedMode(), QSize(85, 85));
        QTRY_COMPARE((restored.roundtrip(), restored.advertisedLogicalSize()), QSize(85, 85));
        configureResolution(false, true, Stored::Quality);
        QVERIFY(restored.roundtrip());
        QCOMPARE(restored.advertisedMode(), QSize(128, 128));
        QCOMPARE(restored.advertisedScale(), 1);
        QCOMPARE(restored.advertisedLogicalSize(), QSize(128, 128));
    }

    // Unlisted applications are off unless the user asks: nothing is known in
    // advance about a program nobody measured.
    configureResolution(true, false, Stored::Quality);
    {
        WaylandClient unlisted;
        QVERIFY(unlisted.initialize());
        QCOMPARE(unlisted.advertisedMode(), QSize(128, 128));
    }
    // With All games switched on, the global profile's Auto tells a game the
    // smaller mode when it connects, as an entry's Auto does: Auto means the
    // same wherever it comes from.
    {
        KConfigGroup group(KSharedConfig::openConfig(QStringLiteral("kwinrc")), QStringLiteral("Effect-upscale"));
        group.writeEntry("UnlistedApplications", true);
        group.deleteEntry("MethodWaylandFullScreen");
        KWin::upscaleSyncConfig(group);
        reconfigure();
        WaylandClient unlisted;
        QVERIFY(unlisted.initialize());
        QCOMPARE(unlisted.advertisedMode(), QSize(85, 85));
    }
    // A program no installed desktop entry calls a game is told nothing by
    // All games: a desktop's own program would draw at the smaller size.
    QVERIFY(upscaleDeclareGame(QCoreApplication::applicationFilePath(), false));
    {
        WaylandClient desktopProgram;
        QVERIFY(desktopProgram.initialize());
        QCOMPARE(desktopProgram.advertisedMode(), QSize(128, 128));
    }

    // A catalogue entry reaches the same client through its program's path,
    // which is the only identity that exists before it has a window, and it
    // does so whether the program is a game or not: an entry names it.
    writeCatalogue(integrationEntry(QStringLiteral("MethodWaylandFullScreen=AdvertisedMode\nResolution=Performance\nOrder=1\n")));
    {
        // A profile that states a resolution of its own gets it, whatever the
        // global one is: a key present in a profile is that game's answer, and
        // there is no negotiation between the two layers any more.
        configureResolution(true, false, Stored::Quality);
        WaylandClient known;
        QVERIFY(known.initialize());
        QCOMPARE(known.advertisedMode(), QSize(64, 64));
    }
    QVERIFY(upscaleDeclareGame(QCoreApplication::applicationFilePath()));

    // A profile that states none follows the global resolution, which is how
    // a person's own global setting reaches the games this package ships.
    writeCatalogue(integrationEntry(QStringLiteral("MethodWaylandFullScreen=AdvertisedMode\nOrder=1\n")));
    {
        configureResolution(true, false, Stored::Quality);
        WaylandClient chosen;
        QVERIFY(chosen.initialize());
        QCOMPARE(chosen.advertisedMode(), QSize(85, 85));

        // What was asked for is reported apart from what arrived: the client
        // is free to ignore the request, and the committed buffer is the only
        // evidence of what it did.
        QSocketNotifier notifier(chosen.descriptor(), QSocketNotifier::Read);
        connect(&notifier, &QSocketNotifier::activated, this, [&chosen]() {
            chosen.dispatch();
        });
        QVERIFY(chosen.show(QSize(64, 64)));
        QTRY_VERIFY2(status().contains(QStringLiteral("85 × 85 requested from Upscale integration test")),
                     qPrintable(status()));
        QVERIFY2(status().contains(QStringLiteral("Supplied input: 64 × 64")), qPrintable(status()));

        // Another connection of this same executable must not overwrite the
        // selected window's advertisement, even on the same output.
        configureResolution(true, false, Stored::Performance);
        WaylandClient later;
        QVERIFY(later.initialize());
        QCOMPARE(later.advertisedMode(), QSize(64, 64));
        // The running one keeps what it was told, and the new wish waits for
        // its next start, which is what the report says.
        const QString waiting = QStringLiteral("64 × 64 from the next start; Upscale integration test was told 85 × 85 as its screen mode");
        QVERIFY2(status().contains(waiting), qPrintable(status()));

        // Changing a setting while the effect stays enabled moves what it
        // would ask for, so the resources of a client that was told otherwise
        // get KWin's own answer back. The client will not read them again, but
        // one that binds the output again, and anything that inspects them,
        // would otherwise see a mode this effect no longer asks for.
        configureResolution(true, false, Stored::Performance);
        QVERIFY(chosen.roundtrip());
        QCOMPARE(chosen.advertisedMode(), QSize(128, 128));
        // What that program was told is still what explains the size it is
        // rendering, so the report of it outlives the resources.
        QVERIFY2(status().contains(waiting), qPrintable(status()));
    }

    // An entry that also names the window cannot be known to match before the
    // window exists. Its program is told nothing: not the entry's answer, and
    // not the global profile's either, because the program is not unlisted,
    // only undecided. Once the window exists the entry claims it, and what the
    // report asks of it is the entry's resolution, not the global one.
    writeCatalogue(integrationEntry(QStringLiteral("WindowClass=org.kde.upscale.integrationtest\n"
                                                   "MethodWaylandFullScreen=AdvertisedMode\nResolution=Performance\nOrder=1\n")));
    configureResolution(true, true, Stored::Quality);
    {
        WaylandClient undecided;
        QVERIFY(undecided.initialize());
        QCOMPARE(undecided.advertisedMode(), QSize(128, 128));
        QSocketNotifier notifier(undecided.descriptor(), QSocketNotifier::Read);
        connect(&notifier, &QSocketNotifier::activated, this, [&undecided]() {
            undecided.dispatch();
        });
        QVERIFY(undecided.show(QSize(64, 64)));
        QTRY_VERIFY2(status().contains(QStringLiteral("Select 64 × 64 in the game")), qPrintable(status()));
    }

    // X11 methods must never reach a native Wayland connection, even when the
    // process identity matches. None also recognizes without making a request.
    for (const QString &method : {QStringLiteral("Off"), QStringLiteral("X11Resize")}) {
        writeCatalogue(integrationEntry(QStringLiteral("MethodWaylandFullScreen=%1\nOrder=1\n"))
                           .arg(method));
        WaylandClient silent;
        QVERIFY(silent.initialize());
        QCOMPARE(silent.advertisedMode(), QSize(128, 128));
    }

    // Native asks for the size the screen already has, which says nothing and
    // would leave the scaler nothing to enlarge either.
    writeCatalogue(integrationEntry(QStringLiteral("MethodWaylandFullScreen=AdvertisedMode\nOrder=1\n")));
    configureResolution(true, false, Stored::Native);
    {
        WaylandClient native;
        QVERIFY(native.initialize());
        QCOMPARE(native.advertisedMode(), QSize(128, 128));
    }

    // A scale-driven client is moved only in whole steps of the output's own
    // scale. This screen has no scale above one, so it offers such a client
    // nothing at all, and the effect says nothing rather than asking for a
    // size the client would ignore.
    writeCatalogue(integrationEntry(QStringLiteral("MethodWaylandFullScreen=AdvertisedModeAndScale\nOrder=1\n")));
    configureResolution(true, false, Stored::Quality);
    {
        WaylandClient scaled;
        QVERIFY(scaled.initialize());
        QCOMPARE(scaled.advertisedMode(), QSize(128, 128));
        QCOMPARE(scaled.advertisedScale(), 1);
    }

    writeCatalogue(QString());
    configureResolution(true, false, {});
    m_effects.call(QStringLiteral("unloadEffect"), QStringLiteral("upscale_test_driver"));
    QCOMPARE(status(), QString());
}

// A program hears its screen mode when it binds the output, and a running one
// is never told again. A wish that changed after its start therefore waits for
// its next start, and the report says so, whichever way the program missed it:
// told nothing because the wish was Native then, or told a mode before the
// wish became Native. The program takes no surface scale: the window is asked
// for one all the same, and the report turns to the next start once the
// window has drawn past the effect's patience without answering.
void UpscaleIntegrationTest::aWishAfterTheStartWaitsForTheNext()
{
    const QDBusReply<bool> loaded = m_effects.call(QStringLiteral("loadEffect"), QStringLiteral("upscale_test_driver"));
    QVERIFY(loaded.isValid() && loaded.value());
    const auto unload = qScopeGuard([this]() {
        writeCatalogue(QString());
        configureResolution(true, false, {});
        m_effects.call(QStringLiteral("unloadEffect"), QStringLiteral("upscale_test_driver"));
    });
    writeCatalogue(integrationEntry(QStringLiteral("MethodWaylandFullScreen=AdvertisedMode\nMinimumPixels=0\nOrder=1\n")));
    const auto shown = [this](WaylandClient &client, QSocketNotifier &notifier, const QSize &size) {
        connect(&notifier, &QSocketNotifier::activated, this, [&client]() {
            client.dispatch();
        });
        return client.show(size);
    };

    configureResolution(true, false, Stored::Native);
    {
        WaylandClient untold(2, false);
        QVERIFY(untold.initialize());
        QCOMPARE(untold.advertisedMode(), QSize(128, 128));
        QSocketNotifier notifier(untold.descriptor(), QSocketNotifier::Read);
        QVERIFY(shown(untold, notifier, QSize(128, 128)));
        configureResolution(true, false, Stored::Quality);
        QVERIFY(untold.presentFrames(35));
        QTRY_VERIFY2(status().contains(QStringLiteral("85 × 85 from the next start of Upscale integration test")), qPrintable(status()));
    }

    {
        WaylandClient told(2, false);
        QVERIFY(told.initialize());
        QCOMPARE(told.advertisedMode(), QSize(85, 85));
        QSocketNotifier notifier(told.descriptor(), QSocketNotifier::Read);
        QVERIFY(shown(told, notifier, QSize(85, 85)));
        QTRY_VERIFY2(status().contains(QStringLiteral("85 × 85 requested from Upscale integration test as its screen mode")),
                     qPrintable(status()));
        configureResolution(true, false, Stored::Native);
        QTRY_VERIFY2(status().contains(QStringLiteral("Native from the next start; Upscale integration test was told 85 × 85 as its screen mode")),
                     qPrintable(status()));
    }
}

// An advertised mode reaches a client that takes its buffer from the modes it
// was told, and nothing else. The same program presenting another way sizes
// its buffer from the configure and ignores it, as SuperTuxKart's Vulkan
// renderer does in its default borderless fullscreen. That window is asked for
// the surface scale instead; a window the advertisement did reach is not.
void UpscaleIntegrationTest::anAdvertisementThatDidNotReachFallsBackToTheSurfaceScale()
{
    const QDBusReply<bool> loaded = m_effects.call(QStringLiteral("loadEffect"), QStringLiteral("upscale_test_driver"));
    QVERIFY(loaded.isValid() && loaded.value());
    writeCatalogue(integrationEntry(QStringLiteral("MethodWaylandFullScreen=AdvertisedMode\nMinimumPixels=0\nOrder=1\n")));
    configureResolution(true, false, Stored::Quality);
    configureDisplay(false, false);
    const auto pump = [this](WaylandClient &client, QSocketNotifier &notifier) {
        connect(&notifier, &QSocketNotifier::activated, this, [&client]() {
            client.dispatch();
        });
    };
    {
        WaylandClient configureSized;
        QVERIFY(configureSized.initialize());
        QCOMPARE(configureSized.advertisedMode(), QSize(85, 85));
        QSocketNotifier notifier(configureSized.descriptor(), QSocketNotifier::Read);
        pump(configureSized, notifier);
        QVERIFY(configureSized.show(QSize(128, 128)));
        QTRY_VERIFY2(configureSized.preferredScale() == 80,
                     qPrintable(QString::number(configureSized.preferredScale()) + QLatin1Char('\n') + status()));
        // The report names the request the window is answering, not the
        // advertisement it ignored.
        QTRY_VERIFY2(status().contains(QStringLiteral("85 × 85 requested from Upscale integration test as its surface scale")),
                     qPrintable(status()));
        QVERIFY(configureSized.show(QSize(85, 85)));
        QVERIFY(configureSized.presentFrames(40));
        // Answered, and so still asked: giving the scale back would make it
        // grow again.
        QCOMPARE(configureSized.preferredScale(), 80);
        QTRY_VERIFY2(status().contains(QStringLiteral("Supplied input: 85 × 85")), qPrintable(status()));
    }
    {
        WaylandClient modeList;
        QVERIFY(modeList.initialize());
        QCOMPARE(modeList.advertisedMode(), QSize(85, 85));
        QSocketNotifier notifier(modeList.descriptor(), QSocketNotifier::Read);
        pump(modeList, notifier);
        QVERIFY(modeList.show(QSize(85, 85)));
        QTRY_VERIFY2(status().contains(QStringLiteral("85 × 85 requested from Upscale integration test as its screen mode")),
                     qPrintable(status()));
        QVERIFY(modeList.presentFrames(40));
        QCOMPARE(modeList.preferredScale(), 120);
    }
    // A game no entry describes, under All games, is asked the same
    // way by the global profile, and the report says so as it does for a
    // listed one, rather than asking the player to choose the size in the game.
    // The global threshold as an earlier case left it is the whole screen;
    // this one, with no entry, has only the global one.
    const KSharedConfig::Ptr config = KSharedConfig::openConfig(QStringLiteral("kwinrc"));
    KConfigGroup global(config, QStringLiteral("Effect-upscale"));
    const int threshold = global.readEntry("MinimumPixels", 0);
    global.writeEntry("MinimumPixels", 0);
    KWin::upscaleSyncConfig(global);
    writeCatalogue(QString());
    configureResolution(true, true, Stored::Quality);
    {
        WaylandClient unlisted;
        QVERIFY(unlisted.initialize());
        QCOMPARE(unlisted.advertisedMode(), QSize(85, 85));
        QSocketNotifier notifier(unlisted.descriptor(), QSocketNotifier::Read);
        pump(unlisted, notifier);
        QVERIFY(unlisted.show(QSize(128, 128)));
        QTRY_VERIFY2(unlisted.preferredScale() == 80,
                     qPrintable(QString::number(unlisted.preferredScale()) + QLatin1Char('\n') + status()));
        QTRY_VERIFY2(status().contains(QStringLiteral("85 × 85 requested from Upscale integration test as its surface scale")),
                     qPrintable(status()));
    }
    global.writeEntry("MinimumPixels", threshold);
    KWin::upscaleSyncConfig(global);
    configureResolution(true, false, {});
    m_effects.call(QStringLiteral("unloadEffect"), QStringLiteral("upscale_test_driver"));
}

// Wine's Wayland driver asks to be fullscreen and then keeps its window at the
// screen it was told, in Windows pixels, one to a logical unit unless Wine's
// own DPI setting says otherwise, whatever the output's scale (Wine 10.0, seen
// at desktop scale 1.05 under KWin 6.3.6, 2026-10-07). Its window is the told
// pixels in logical units, larger than the output where the desktop is scaled
// twice, as this case runs it in the session with outputs, and its picture is
// the told size. That is drawn over the output like a window of the told size.
void UpscaleIntegrationTest::drawsAWindowOfTheToldPixelsOverItsOutput()
{
    const QDBusReply<bool> loaded = m_effects.call(QStringLiteral("loadEffect"), QStringLiteral("upscale_test_driver"));
    QVERIFY(loaded.isValid() && loaded.value());
    const auto unload = qScopeGuard([this]() {
        writeCatalogue(QString());
        configureResolution(true, false, {});
        m_effects.call(QStringLiteral("unloadEffect"), QStringLiteral("upscale_test_driver"));
    });
    writeCatalogue(integrationEntry(QStringLiteral("MethodWaylandFullScreen=AdvertisedMode\nMinimumPixels=0\nOrder=1\n")));
    configureResolution(true, false, Stored::Quality);
    WaylandClient game;
    QVERIFY(game.initialize(true));
    QCOMPARE(game.advertisedMode(), QSize(85, 85));
    QVERIFY(game.show(QSize(85, 85)));
    game.resize(QSize(85, 85));
    QTRY_VERIFY2(status().contains(QStringLiteral("Supplied input: 85 × 85")) && status().contains(QStringLiteral("FSR 1, sharpening")),
                 qPrintable(status()));
}

// Integer enlarges by whole factors, and FSR by two alone under it, so Quality's
// two thirds would be told and then refused, and the game left as small as it
// was told in the corner (vkmark on pcjensd, 2026-10-11). The share told under
// Integer is the whole factor's nearest it, half of the 128 × 128 screen.
void UpscaleIntegrationTest::advertisesAWholeFactorsShareUnderInteger()
{
    const QDBusReply<bool> loaded = m_effects.call(QStringLiteral("loadEffect"), QStringLiteral("upscale_test_driver"));
    QVERIFY(loaded.isValid() && loaded.value());
    const auto unload = qScopeGuard([this]() {
        writeCatalogue(QString());
        configureResolution(true, false, {});
        m_effects.call(QStringLiteral("unloadEffect"), QStringLiteral("upscale_test_driver"));
    });
    writeCatalogue(integrationEntry(QStringLiteral("MethodWaylandFullScreen=AdvertisedMode\nMinimumPixels=0\nOrder=1\nGeometry=Integer\n")));
    configureResolution(true, false, Stored::Quality);
    WaylandClient game;
    QVERIFY(game.initialize(true));
    QCOMPARE(game.advertisedMode(), QSize(64, 64));
    QVERIFY(game.show(QSize(64, 64)));
    game.resize(QSize(64, 64));
    QTRY_VERIFY2(status().contains(QStringLiteral("Supplied input: 64 × 64")) && status().contains(QStringLiteral("enlarged 2 times")),
                 qPrintable(status()));
}

// A window opens with KWin's Scale effect animating it in, 200 ms in which its
// pass is scaled and translucent and the effect hands it back. A window of the
// told size was drawn as it is for that long, small in the corner (vkmark on
// pcjensd, 2026-10-11). The effect claims the opening of a window it enlarges,
// as KWin's effects claim one from each other, so that it is enlarged from the
// first frame it is drawn in.
void UpscaleIntegrationTest::enlargesAToldWindowFromItsFirstFrame()
{
    // Loaded by default where KWin animates, and only there; see the session
    // upscale-integration-animated. Asked first, so that a skip leaves nothing
    // loaded for the cases after it.
    m_effects.call(QStringLiteral("loadEffect"), QStringLiteral("scale"));
    const QDBusReply<bool> scale = m_effects.call(QStringLiteral("isEffectLoaded"), QStringLiteral("scale"));
    if (!scale.isValid() || !scale.value()) {
        QSKIP("KWin animates nothing in this session");
    }
    const QDBusReply<bool> loaded = m_effects.call(QStringLiteral("loadEffect"), QStringLiteral("upscale_test_driver"));
    QVERIFY(loaded.isValid() && loaded.value());
    const auto unload = qScopeGuard([this]() {
        writeCatalogue(QString());
        configureResolution(true, false, {});
        m_effects.call(QStringLiteral("unloadEffect"), QStringLiteral("scale"));
        m_effects.call(QStringLiteral("unloadEffect"), QStringLiteral("upscale_test_driver"));
    });
    writeCatalogue(integrationEntry(QStringLiteral("MethodWaylandFullScreen=AdvertisedMode\nMinimumPixels=0\nOrder=1\n")));
    configureResolution(true, false, Stored::Quality);
    WaylandClient game;
    QVERIFY(game.initialize(true));
    QCOMPARE(game.advertisedMode(), QSize(85, 85));
    QVERIFY(game.show(QSize(85, 85)));
    game.resize(QSize(85, 85));
    QTRY_VERIFY2(status().contains(QStringLiteral("drawnUntilCaptured: org.kde.upscale.integrationtest:")), qPrintable(status()));
    QVERIFY2(status().contains(QStringLiteral("drawnUntilCaptured: org.kde.upscale.integrationtest:1 ")), qPrintable(status()));
}
