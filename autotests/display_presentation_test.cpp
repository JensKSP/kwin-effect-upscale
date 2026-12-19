/*
    SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

#include "display_test.h"

using namespace KWin;

#if !UPSCALE_REGION_API
namespace
{
// A screen whose render loop can be replaced, the way newer KWin replaces it.
class ReplaceableLoopOutput : public Output
{
public:
    RenderLoop *renderLoop() const override
    {
        return m_loop.get();
    }

    void replaceLoop()
    {
        m_loop.reset();
        m_loop = std::make_unique<RenderLoop>(this);
    }

    void present(int frames, std::chrono::milliseconds interval)
    {
        for (int frame = 0; frame < frames; ++frame) {
            m_timestamp += interval;
            Q_EMIT m_loop->framePresented(m_loop.get(), m_timestamp, PresentationMode::VSync);
        }
    }

private:
    std::unique_ptr<RenderLoop> m_loop;
    std::chrono::nanoseconds m_timestamp = std::chrono::seconds(1);
};
}
#endif

// KWin master gives a screen a new render loop whenever the outputs change.
// Nothing tells the display except the old loop going away, and it must not
// keep reporting the rate it last measured on that one.
void UpscaleDisplayTest::followsAReplacedRenderLoop()
{
#if UPSCALE_REGION_API
    QSKIP("an output's render loop cannot be replaced from outside this KWin");
#else
    ReplaceableLoopOutput screen;
    screen.replaceLoop();
    UpscaleDisplay display;
    display.measure(&screen);
    const auto rate = [&]() {
        UpscaleSnapshot snapshot;
        display.applyMeasurements(snapshot, nullptr, &screen);
        return snapshot.presentedRate;
    };
    screen.present(20, std::chrono::milliseconds(20));
    QCOMPARE(rate(), 50.0);

    screen.replaceLoop();
    // What was measured on the old loop goes once the new one is followed.
    QTRY_VERIFY(rate() < 0);
    screen.present(20, std::chrono::milliseconds(10));
    QCOMPARE(rate(), 100.0);
#endif
}

// KWin replaces the loops of all screens at once, and the pointer or the game
// may move to another screen before the display hears of it. What it measures
// there has nothing to do with the loop that went.
void UpscaleDisplayTest::keepsTheRateOfAnotherScreen()
{
#if UPSCALE_REGION_API
    QSKIP("an output's render loop cannot be replaced from outside this KWin");
#else
    ReplaceableLoopOutput left;
    ReplaceableLoopOutput right;
    left.replaceLoop();
    right.replaceLoop();
    UpscaleDisplay display;
    display.measure(&left);
    left.replaceLoop();
    display.measure(&right);
    right.present(20, std::chrono::milliseconds(20));

    QCoreApplication::sendPostedEvents();
    UpscaleSnapshot snapshot;
    display.applyMeasurements(snapshot, nullptr, &right);
    QCOMPARE(snapshot.presentedRate, 50.0);
#endif
}
