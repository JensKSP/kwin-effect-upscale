/*
    SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

#include "display.h"

#include "effect/effecthandler.h"

#include <QFontDatabase>

#include <array>

namespace KWin
{

UpscaleDisplay::UpscaleDisplay()
{
    m_expiry.setSingleShot(true);
    // The timed announcement disappears on its own. Nothing else would repaint
    // the area if the game stopped drawing, so ask for that one repaint here.
    connect(&m_expiry, &QTimer::timeout, this, []() {
        // Only a loaded effect has a compositor to ask for a repaint. The
        // display is also driven directly by tests, where there is none.
        if (effects) {
            effects->addRepaintFull();
        }
    });
}

UpscaleDisplay::~UpscaleDisplay() = default;

void UpscaleDisplay::reconfigure()
{
    hide();
    // Changed settings are announced afresh, as the handbook asks; hiding
    // alone, which also happens whenever focus briefly leaves the game, is not.
    m_announced.clear();
    m_announcement.clear();
    m_announcedAt.invalidate();
    m_expiry.stop();
}

void UpscaleDisplay::applySettings(const UpscaleSettings &settings)
{
    // On unless a configuration file says otherwise. The settings page
    // stopped offering this, so in practice it is the four choices below
    // that decide whether anything is drawn.
    m_enabled = settings.switchedOn(UpscaleSetting::Osd);
    m_detection = settings.switchedOn(UpscaleSetting::OsdDetection);
    m_summary = settings.switchedOn(UpscaleSetting::OsdSummary);
    m_statistics = settings.switchedOn(UpscaleSetting::OsdStatistics);
    m_developer = settings.switchedOn(UpscaleSetting::OsdDeveloper);
    // A file edited by hand can name one corner twice. Separating them here
    // means the quarter each block is confined to below belongs to it alone,
    // so nothing downstream has to cope with two blocks in one place.
    std::array<UpscaleCorner, 3> corners{
        settings.corner(UpscaleSetting::AnnouncementPosition),
        settings.corner(UpscaleSetting::StatisticsPosition),
        settings.corner(UpscaleSetting::DeveloperPosition),
    };
    upscaleSeparateCorners(corners);
    m_announcementCorner = corners[0];
    m_statisticsCorner = corners[1];
    m_developerCorner = corners[2];
    m_timeout = settings.value(UpscaleSetting::OsdTimeout);
}

bool UpscaleDisplay::enabled(const UpscaleSettings &settings)
{
    return settings.switchedOn(UpscaleSetting::Osd)
        && (settings.switchedOn(UpscaleSetting::OsdDetection) || settings.switchedOn(UpscaleSetting::OsdSummary)
            || settings.switchedOn(UpscaleSetting::OsdStatistics) || settings.switchedOn(UpscaleSetting::OsdDeveloper));
}

bool UpscaleDisplay::activeFor(EffectWindow *window, const UpscaleSettings &settings) const
{
    // The next window can override a globally disabled display. Decide from
    // its preferences before paint hooks run, not from the last window shown.
    return enabled(settings) && (settings.switchedOn(UpscaleSetting::OsdStatistics) || settings.switchedOn(UpscaleSetting::OsdDeveloper) || window != m_announced || !m_announcedAt.isValid() || m_announcedAt.elapsed() < qint64(settings.value(UpscaleSetting::OsdTimeout)) * 1000);
}

void UpscaleDisplay::countClientUpdate(EffectWindow *window)
{
    // Count only the window whose sample is running, including a refused
    // fullscreen window. Other clients' commits are not this window's rate.
    if (window == m_announced && m_sampled.isValid()) {
        ++m_clientUpdates;
    }
}

void UpscaleDisplay::countRepaint()
{
    ++m_repaints;
}

bool UpscaleDisplay::wantsSnapshot(EffectWindow *window) const
{
    // Deliberately slow: this is a state display, not an animation, and a game
    // running at full speed must not pay for formatting it on every frame.
    constexpr qint64 composeInterval = 500;
    return window != m_announced || !m_composed.isValid() || m_composed.elapsed() >= composeInterval;
}

void UpscaleDisplay::measure(UpscaleOutput *screen)
{
    if (m_measured == screen) {
        return;
    }
    // Frame times from two screens are not one distribution, and a screen
    // that was unplugged has nothing left to say about the next one.
    disconnect(m_presentation);
    disconnect(m_replacement);
    m_presented.reset();
    m_presentationMode = -1;
    m_measured = screen;
    RenderLoop *loop = upscaleRenderLoop(screen);
    if (!loop) {
        return;
    }
    m_presentation = connect(loop, &RenderLoop::framePresented, this,
                             [this](RenderLoop *, std::chrono::nanoseconds timestamp, PresentationMode mode) {
        // The moment the screen showed it, not the moment anything drew it.
        m_presented.record(double(timestamp.count()) / 1000000.0);
        m_presentationMode = int(mode);
    });
    // Where the compositor owns the render loops, it replaces all of them
    // whenever the outputs change, while the screen stays the same one. Start
    // over on the new loop then, or the last rate would be reported for good.
    // Queued, because KWin destroys the old loop before it creates the new.
    m_replacement = connect(loop, &QObject::destroyed, this, [this, screen]() {
        // Disconnecting does not take back a call that is already queued, and
        // another screen may be measured by the time it arrives.
        if (m_measured == screen) {
            m_measured.clear();
            measure(screen);
        }
    }, Qt::QueuedConnection);
}

// How far back the rate on the heads-up display reaches: one second, the
// interval every frame-rate counter has used since they existed. It is a span
// of time rather than a count of frames, so it means the same on a 60 Hz
// television as on a 240 Hz monitor, where a thousand frames is 4.3 seconds
// and an average that long hides what the game is doing. Shorter was tried at
// half a second and reads as jumping about; the tail figures keep the whole
// window, which is what makes them worth quoting.
constexpr double upscaleRecentWindow = 1000;

void UpscaleDisplay::update(UpscaleSnapshot snapshot, EffectWindow *window, const UpscaleSettings &settings)
{
    applySettings(settings);
    if (window != m_announced) {
        resetSampling();
    }
    // How long counting runs before it becomes a reported rate. The interval
    // is part of what the display says, so that a rate is never presented
    // without the window it was measured over.
    constexpr qint64 sampleInterval = 1000;
    if (!m_sampled.isValid()) {
        m_sampled.start();
    } else if (m_sampled.elapsed() >= sampleInterval) {
        const double seconds = double(m_sampled.restart()) / 1000;
        m_clientUpdateRate = m_clientUpdates / seconds;
        m_repaintRate = m_repaints / seconds;
        m_interval = seconds;
        m_clientUpdates = 0;
        m_repaints = 0;
    }
    snapshot.presentedRate = m_presented.averageRate();
    snapshot.presentedRecent = m_presented.recentRate(upscaleRecentWindow);
    snapshot.presentedLow = m_presented.lowRate(0.01);
    snapshot.presentedPercentile = m_presented.percentileFrameTime(0.99);
    snapshot.presentedWorst = m_presented.worstFrameTime();
    snapshot.presentedFrames = int(m_presented.frames());
    snapshot.presentation = m_presentationMode;
    snapshot.clientUpdates = m_clientUpdateRate;
    snapshot.repaints = m_repaintRate;
    snapshot.interval = m_interval;
    // Say how old the numbers are instead of implying they are current. A game
    // that stops supplying frames stops advancing this display as well.
    snapshot.sampleAge = m_interval > 0 ? double(m_sampled.elapsed()) / 1000 : 0;
    m_snapshot = snapshot;

    m_announcement = upscaleAnnouncement(m_snapshot);
    if (window != m_announced || !m_announcedAt.isValid()) {
        m_announced = window;
        m_announcedAt.start();
        m_expiry.start(m_timeout * 1000);
    }
    m_composed.start();
    compose();
}

void UpscaleDisplay::compose()
{
    if (!m_enabled || !(m_detection || m_summary || m_statistics || m_developer) || !m_composed.isValid()) {
        releaseBlocks();
        return;
    }
    QStringList timed;
    const bool announcing = m_announcedAt.isValid() && m_announcedAt.elapsed() < qint64(m_timeout) * 1000;
    if (announcing && m_detection) {
        timed.append(m_announcement);
    }
    if (announcing && m_summary) {
        timed.append(upscaleBasicSummary(m_snapshot));
    }
    // Three texts, laid out separately. A block a person did not ask for is
    // given no text at all, which is also what releases what it was holding.
    // Turning the developer dump on no longer changes the view beside it: the
    // measurements are their own block, in their own place, either way.
    // The session's fixed-width font, read again each time: a change to it in
    // the session's settings reaches the blocks at their next update.
    const QFont font = QFontDatabase::systemFont(QFontDatabase::FixedFont);
    for (UpscaleOverlay *overlay : {&m_announcementOverlay, &m_statisticsOverlay, &m_developerOverlay}) {
        overlay->setFont(font);
    }
    m_announcementOverlay.setText(timed.join(QLatin1Char('\n')), m_snapshot.outputScale);
    // Larger than the rest: this is the block read at a glance mid-game, from
    // as far away as the player is sitting, and it holds five figures for it.
    constexpr double headsUpEmphasis = 1.6;
    m_statisticsOverlay.setText(m_statistics ? upscaleHeadsUp(m_snapshot) : QString(), m_snapshot.outputScale, headsUpEmphasis);
    m_developerOverlay.setText(m_developer ? upscaleDeveloperInformation(m_snapshot) : QString(), m_snapshot.outputScale);
}

void UpscaleDisplay::releaseBlocks()
{
    m_announcementOverlay.release();
    m_statisticsOverlay.release();
    m_developerOverlay.release();
}

void UpscaleDisplay::applyMeasurements(UpscaleSnapshot &snapshot, EffectWindow *window, UpscaleOutput *screen) const
{
    // Measurements belong to the window and the screen they were taken from.
    // A status question can name a different one — the settings page asks
    // about whatever is active — and answering it with these would report one
    // window's frame rate as another's. Frames belong to the screen, because
    // that is what presents them; the counted rates belong to the window,
    // because that is what committed and was painted.
    // The frames come from the running statistics rather than from the last
    // snapshot this display composed. The screen is followed whether or not
    // anything is drawn on it, so a report asked for while the display is
    // switched off still has frames to give; reading the composed snapshot
    // would answer "nothing has been presented" for a screen that is plainly
    // presenting. No frames at all is the one case worth testing, because the
    // rest are only meaningful once intervals have been counted.
    if (m_presented.frames() > 0 && screen && screen == m_measured) {
        snapshot.presentedRate = m_presented.averageRate();
        snapshot.presentedRecent = m_presented.recentRate(upscaleRecentWindow);
        snapshot.presentedLow = m_presented.lowRate(0.01);
        snapshot.presentedPercentile = m_presented.percentileFrameTime(0.99);
        snapshot.presentedWorst = m_presented.worstFrameTime();
        snapshot.presentedFrames = int(m_presented.frames());
        snapshot.presentation = m_presentationMode;
    }
    // The counted rates are the display's own sampling, which only runs while
    // it is following a window, so they stay as the last completed sample.
    if (m_clientUpdateRate >= 0 && window && window == m_announced) {
        snapshot.clientUpdates = m_clientUpdateRate;
        snapshot.repaints = m_repaintRate;
        snapshot.interval = m_interval;
        snapshot.sampleAge = m_snapshot.sampleAge;
    }
}

void UpscaleDisplay::paint(const RenderTarget &target, const RenderViewport &viewport, const UpscaleRectF &screen)
{
    // The timed part may have expired since the text was composed, and the
    // rest of it stays as it is. Recomposing is a string comparison when
    // nothing changed.
    compose();
    // The margin keeps the text off the edge of a television, which overscans.
    constexpr double margin = 32;
    const auto size = screen.size();
    UpscaleCornerLayout layout(screen.topLeft(), QSizeF(size.width(), size.height()), margin);
    m_drawn = false;
    const auto draw = [&](UpscaleOverlay &block, UpscaleCorner corner) {
        if (block.isEmpty()) {
            return;
        }
        // Each block is laid out to fit the quarter its corner owns before it
        // is placed in it. That, and not the placement, is what keeps a block
        // off its neighbours: at a high scale factor the text stays the size
        // it has to be read at while the output's logical size shrinks, so a
        // block that fitted comfortably at 1:1 wants three quarters of the
        // screen at scale 3.
        block.fit(layout.budget(corner));
        m_drawn = block.paint(target, viewport, layout.place(corner, block.size())) || m_drawn;
    };
    // The corners are distinct, so the order below no longer decides anything.
    // It is kept because a configuration separated on the way in can still put
    // two blocks together when there are more blocks than corners, and then
    // the view the player keeps on screen is the one that should not move.
    draw(m_statisticsOverlay, m_statisticsCorner);
    draw(m_developerOverlay, m_developerCorner);
    draw(m_announcementOverlay, m_announcementCorner);
}

QString UpscaleDisplay::text() const
{
    QStringList blocks;
    for (const UpscaleOverlay *block : {&m_announcementOverlay, &m_statisticsOverlay, &m_developerOverlay}) {
        if (!block->isEmpty()) {
            blocks.append(block->text());
        }
    }
    return blocks.join(QLatin1Char('\n'));
}

bool UpscaleDisplay::drawn() const
{
    return m_drawn;
}

void UpscaleDisplay::hide()
{
    const bool wasDrawn = m_drawn;
    m_drawn = false;
    releaseBlocks();
    // Which window was announced, and when, is kept: focus that leaves the game
    // and returns would otherwise announce the same window again with a full
    // timeout, every time, so the message never seemed to go away (seen with
    // Extreme Tux Racer on pcjensd, 2026-10-11). A different window, or the
    // same one after reconfigure(), is announced anew.
    m_composed.invalidate();
    resetSampling();
    // Only a loaded effect has a compositor to ask, and only a display that
    // reached the screen leaves anything behind to erase.
    if (wasDrawn && effects) {
        effects->addRepaintFull();
    }
}

void UpscaleDisplay::resetSampling()
{
    // Only what the announcement itself counted. The frames the screen
    // presented belong to the screen, and measure() ends their life when it
    // changes. Clearing them here would discard the measurement on every
    // frame composed with the display switched off, because that path hides
    // the display, and nothing would ever be left to report.
    m_sampled.invalidate();
    m_clientUpdates = 0;
    m_repaints = 0;
    m_clientUpdateRate = -1;
    m_repaintRate = -1;
    m_interval = 0;
}

} // namespace KWin
