/*
    SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

// What becomes of a game that was made smaller for the effect to enlarge once
// the effect finds it cannot draw it.

#include "integration_test.h"
#include "wayland_client.h"

#include <QDBusReply>
#include <QScopeGuard>
#include <QSocketNotifier>
#include <QTest>

// Auto makes a fullscreen window smaller, and only the effect's drawing makes
// it cover its screen. On an output whose colours the effect does not support
// the window has to get its size back, and is not made smaller again until the
// output changes.
void UpscaleIntegrationTest::givesBackTheSizeOfAWindowItCannotDraw()
{
    const QDBusReply<bool> loaded = m_effects.call(QStringLiteral("loadEffect"), QStringLiteral("upscale_test_driver"));
    QVERIFY(loaded.isValid() && loaded.value());
    const auto unload = qScopeGuard([this]() {
        configureColors(false);
        writeCatalogue(QString());
        configureResolution(true, false, {});
        m_effects.call(QStringLiteral("unloadEffect"), QStringLiteral("upscale_test_driver"));
    });
    writeCatalogue(integrationEntry(QStringLiteral("MethodWaylandFullScreen=Auto\nMinimumPixels=0\nOrder=1\n")));
    configureResolution(true, false, Stored::Quality);
    configureDisplay(false, false);
    const QSize full(128, 128);
    const QSize smaller(85, 85);
    const QString enlarged = QStringLiteral("FSR 1, sharpening");
    WaylandClient game(2, false);
    QVERIFY(game.initialize());
    QCOMPARE(game.configuredSize(), smaller);
    QSocketNotifier notifier(game.descriptor(), QSocketNotifier::Read);
    connect(&notifier, &QSocketNotifier::activated, this, [&game]() {
        game.dispatch();
    });
    QVERIFY(game.show(smaller));
    QTRY_VERIFY2(status().contains(enlarged), qPrintable(status()));
    configureColors(true);
    QTRY_VERIFY2(game.configuredSize() == full, qPrintable(status()));
    QVERIFY(game.show(full));
    // Longer than Auto waits for an answer before it makes a window smaller.
    QVERIFY(game.presentFrames(40));
    QCOMPARE(game.configuredSize(), full);
    QVERIFY2(!status().contains(enlarged), qPrintable(status()));
    // Its size is not why it is not scaled.
    QVERIFY2(status().contains(QStringLiteral("color handling is not supported")), qPrintable(status()));
    configureColors(false);
    QTRY_VERIFY2((game.presentFrames(1), game.configuredSize() == smaller), qPrintable(status()));
}

// The colours are those of one output. On another the window is made smaller and
// enlarged like any other, although it was refused where it came from.
void UpscaleIntegrationTest::drawsOnAnotherOutputWhatItCannotDrawOnTheFirst()
{
    if (qEnvironmentVariableIntValue("UPSCALE_TEST_OUTPUT_COUNT") < 2) {
        QSKIP("needs a second output to move to");
    }
    const auto restore = qScopeGuard([this]() {
        configureColors(false);
        stopAdvertising();
    });
    startAdvertising(QStringLiteral("Auto"));
    if (QTest::currentTestFailed()) {
        return;
    }
    configureDisplay(false, false);
    // Scales in 120ths: the output's two, and Quality's two thirds of it.
    const int full = 240;
    const int smaller = 160;
    const QString refused = QStringLiteral("color handling is not supported");
    {
        WaylandClient game;
        // On the first output, the one whose colours the driver refuses: left
        // to KWin, the window may open on the other and never be refused.
        QVERIFY(game.initialize(true, 0));
        QSocketNotifier notifier(game.descriptor(), QSocketNotifier::Read);
        connect(&notifier, &QSocketNotifier::activated, this, [&game]() {
            game.dispatch();
        });
        QVERIFY(game.show(QSize(128, 128)));
        QTRY_VERIFY2(game.preferredScale() == smaller, qPrintable(status()));
        QVERIFY(game.show(QSize(85, 85)));
        QVERIFY(game.presentFrames(5));
        configureColors(true);
        QTRY_VERIFY2(game.preferredScale() == full && status().contains(refused), qPrintable(status()));
        QVERIFY(game.show(QSize(128, 128)));
        game.fullscreen(false);
        QVERIFY(game.roundtrip());
        game.fullscreen(true, 1);
        QTRY_VERIFY2((game.presentFrames(1), game.preferredScale() == smaller), qPrintable(status()));
        QVERIFY2(!status().contains(refused), qPrintable(status()));
        QVERIFY2(status().contains(QStringLiteral("unsupportedColors=1")), qPrintable(status()));
    }
    // Nothing is kept of it once it is gone.
    QTRY_VERIFY2(status().contains(QStringLiteral("unsupportedColors=0")), qPrintable(status()));
}
