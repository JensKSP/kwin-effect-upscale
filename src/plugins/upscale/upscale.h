/*
    SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

#pragma once

#include "application.h"
#include "compatibility.h"
#include "diagnostics.h"
#include "display.h"
#include "eligibility.h"
#include "glresource.h"
#include "settings.h"

#include <QHash>
#include <QPointer>
#include <QString>
#include <QVariantMap>

#include <memory>

namespace KWin
{

class UpscaleModeOverride;
class UpscalePictureInput;
class UpscaleWaylandScale;
class UpscaleX11Resolution;
class UpscaleScaler;
class Window;

/** Scales one eligible surface per output from its supplied buffer size. */
class UpscaleEffect : public Effect
{
    Q_OBJECT
    // Declared before status so that the support information KWin assembles
    // from these properties keeps the single-line identity ahead of the
    // multi-line status, which is what the measurement tools parse.
    Q_PROPERTY(QString build READ build)
    Q_PROPERTY(QString status READ status)

public:
    UpscaleEffect();
    // The supplied renderer is borrowed until a render-device change replaces
    // it. A null renderer uses KWin's scene renderer.
    explicit UpscaleEffect(ItemRenderer *renderer);
    ~UpscaleEffect() override;

    static bool supported();

    void reconfigure(ReconfigureFlags flags) override;
    UpscalePaintResult paintScreen(const RenderTarget &target, const RenderViewport &viewport, int mask,
                                   const UpscaleRegion &region, UpscaleOutput *screen) override;
#if UPSCALE_PREPAINT_PRESENT_TIME
    void prePaintScreen(ScreenPrePaintData &data, std::chrono::milliseconds presentTime) override;
#else
    void prePaintScreen(ScreenPrePaintData &data) override;
#endif
    bool isActive() const override;
    bool blocksDirectScanout() const override;
    /** Whether the X11 resolution control has nothing in flight; see UpscaleX11Resolution::settled(). */
    bool x11RequestsSettled() const;
    /** How often X11 validation has judged a request; see UpscaleX11Resolution::judgements(). */
    int x11Judgements() const;
    /**
     * How much the effect keeps per window and per program, as name=count
     * pairs. A test compares it across programs coming and going, to show
     * that nothing piles up for the ones that are gone.
     */
    QString records() const;
    /** What a submission report is made of for @p window; see UpscaleIdentityService::reportFacts(). */
    QVariantMap reportFacts(EffectWindow *window) const;
    int requestedEffectChainPosition() const override;
#if UPSCALE_DRAW_WINDOW_DEVICE
    bool drawWindow(RenderDevice *device, const RenderTarget &target, const RenderViewport &viewport,
                    EffectWindow *window, int mask, const UpscaleRegion &region, WindowPaintData &data) override;
#else
    UpscalePaintResult drawWindow(const RenderTarget &target, const RenderViewport &viewport, EffectWindow *window,
                                  int mask, const UpscaleRegion &region, WindowPaintData &data) override;
#endif
    QString build() const;
    QString status() const;
    /**
     * The effect's own screen pass: what it draws after the chain has painted
     * the frame. Separate from paintScreen so that it can be driven against a
     * different target than the one the chain painted into.
     */
    void paintDisplay(const RenderTarget &target, const RenderViewport &viewport, UpscaleOutput *screen);
    /**
     * What prePaintScreen() adds to KWin's preparation of a frame: the whole
     * output painted in the frame in which a window starts or stops being
     * enlarged on it, and in every frame a window is drawn over it. Separate
     * for the same reason as paintDisplay().
     */
    void preparePaintArea(ScreenPrePaintData &data);

private:
#if UPSCALE_RENDER_DEVICE_API
    void watchRenderDevices();
    bool setRenderDevice(RenderDevice *device);
#endif
    // Prepare selection, settings and resolution requests for this paint pass.
    // Queries below only read the result or inspect current window state.
    void prepareFrame(UpscaleOutput *output);
    // The window this effect would scale, or null with the one condition that
    // refused it. Paint passes share this decision with their diagnostics.
    EffectWindow *candidate(UpscaleRefusal *refusal = nullptr, UpscaleOutput *output = nullptr) const;
    EffectWindow *findCandidate(UpscaleRefusal *refusal, UpscaleOutput *output) const;
    // The window the on-screen display describes: the candidate, or else
    // what explained() names.
    EffectWindow *displayed() const;
    // The active window the display explains when nothing was selected: one
    // presenting full screen that this effect was meant to act on and
    // refused, or, when the person asked for it, any window presenting full
    // screen. Null for everything else, which is most of the desktop.
    static EffectWindow *explained();
    // The render target is the frame being painted, and null when the caller
    // is outside a paint pass and colour is therefore not observable.
    UpscaleSnapshot snapshot(EffectWindow *window, const RenderTarget *target) const;
    void describeApplication(UpscaleSnapshot &state, const Window *window, UpscalePresentation presentation) const;
    void watchWindow(EffectWindow *window);
    void watchOutput(UpscaleOutput *output);
    UpscaleRefusal rememberPassRefusal(EffectWindow *window, UpscaleRefusal refusal);
    void releaseWhatTheGameLeftBehind();

    // Reuse selection only within one synchronous screen paint. Outside it,
    // queries must see current buffer, geometry, focus and lock state.
    bool m_inPaint = false;
    UpscaleOutput *m_paintOutput = nullptr;
    struct FrameSelection
    {
        UpscaleOutput *output = nullptr;
        QPointer<EffectWindow> window;
        UpscaleRefusal refusal = UpscaleRefusal::NoWindow;
        UpscaleSettings settings;
        bool valid = false;
    };
    FrameSelection m_frame;
    UpscaleGLResource<UpscaleScaler> m_scaler;
    // Talks to a recognized application when it connects, which is before any
    // window of it exists. It therefore outlives individual windows and is
    // created once, not per candidate.
    std::unique_ptr<UpscaleModeOverride> m_modeOverride;
    std::unique_ptr<UpscaleX11Resolution> m_x11Resolution;
    std::unique_ptr<UpscaleWaylandScale> m_waylandScale;
    // Maps the pointer onto a Wayland window's picture where it has bars.
    std::unique_ptr<UpscalePictureInput> m_pictureInput;
    // The window drawn over each output, from its last frame; see upscale_over.cpp.
    QHash<UpscaleOutput *, QPointer<EffectWindow>> m_drawnOver;
    // The window each output's last frame enlarged; see preparePaintArea().
    QHash<UpscaleOutput *, QPointer<EffectWindow>> m_enlarged;
    bool enlarged(const EffectWindow *window) const;
    void shareToldModes();
    bool coveredByDrawn(EffectWindow *window) const;
    EffectWindow *drawnAt(const QPointF &position) const;

    /** Auto's Wayland half for the selected window, or giving its scale back. */
    void askForSmallerBuffer(UpscaleOutput *output, EffectWindow *candidate, const UpscaleApplication *claimed);
    bool autoWaiting() const;
    // Refused windows are independent, and each is refused on the output it was
    // painted on alone. A colour or configuration change of that output ends the
    // refusal without reconfiguration.
    struct ColorRefusal
    {
        QPointer<EffectWindow> window;
        QPointer<UpscaleOutput> output;
    };
    QList<ColorRefusal> m_unsupportedColors;
    bool colorsRefused(EffectWindow *window) const;
    bool m_failed = false;
    bool cannotDraw(EffectWindow *window) const;
    UpscaleRefusal refusalOf(EffectWindow *window) const;
    void rememberFailure();
    void rememberUnsupportedColors(EffectWindow *window);
    void forgetUnsupportedColors(UpscaleOutput *output = nullptr);
    void giveBackWhatCannotBeDrawn(UpscaleOutput *output);
    // The largest texture this GPU will allocate, read from the driver rather
    // than assumed. The scaler needs one at the destination size.
    int m_maximumTexture = 0;
    ItemRenderer *m_renderer = nullptr;
    // The buffer each window's last frame enlarged, the filter chosen for it
    // and what drew it: the profile that answers for the window can change
    // before the next frame.
    struct Rendered
    {
        QSize input;
        UpscaleFilter chosen = UpscaleFilter::Fsr;
        UpscaleFilter filter = UpscaleFilter::Fsr;
        double sharpening = 0;
    };
    QHash<EffectWindow *, Rendered> m_renderedInputs;
    void rememberRendered(EffectWindow *window, const Rendered &rendered);
    // Filters the log has named as refused since the settings were last applied.
    QList<UpscaleFilter> m_refusedFilters;
    // Why the last paint pass over the candidate could not be replaced. It
    // describes one frame rather than the window, so it is diagnostic only and
    // never keeps the next frame from being scaled.
    QHash<EffectWindow *, UpscaleRefusal> m_passRefusals;
    UpscaleDisplay m_display;
    UpscaleDiagnostics m_diagnostics;
    // The build this effect came from. Empty where the generated record is not
    // part of the build, as in a copy of this folder inside KWin.
    QString m_build;
};

} // namespace KWin
