/*
    SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

#include "egl_factory.h"
#include "eligibility.h"
#include "test_pointer.h"
#include "upscale.h"

#include "core/outputbackend.h"
#include "core/outputconfiguration.h"
#include "effect/effecthandler.h"
#include "effect/effectwindow.h"
#include "input.h"
#include "main.h"
#include "opengl/eglcontext.h"
#include "opengl/egldisplay.h"
#include "opengl/glframebuffer.h"
#include "opengl/glvertexbuffer.h"
#include "pointer_input.h"
#include "scene/imageitem.h"
#include "scene/surfaceitem.h"
#include "scene/windowitem.h"
#include "wayland/pointerconstraints_v1.h"
#include "wayland/seat.h"
#include "wayland/surface.h"
#include "wayland_server.h"
#include "window.h"
#include "workspace.h"

#include <KConfigGroup>
#include <KSharedConfig>

#include <QFile>
#include <QHash>
#include <QStandardPaths>
#include <QTimer>

#include <array>
#include <atomic>
#include <cmath>
#include <cstring>
#include <functional>
#include <optional>

namespace KWin
{

// KWin 6.3's virtual backend requires a DRM device for OpenGL. Run its real
// window lifecycle with QPainter, and supply a deterministic capture renderer
// for the effect's offscreen GL passes. Pixel filtering is tested separately
// with real textures. This boundary does not test client GPU-buffer import.
class CaptureRenderer : public ItemRenderer
{
public:
    void renderBackground(const RenderTarget &, const RenderViewport &, const UpscaleRegion &) override
    {
    }

#if UPSCALE_REGION_API
    void renderItem(const RenderTarget &target, const RenderViewport &viewport, Item *item, int mask,
                    const UpscaleRegion &region, const WindowPaintData &,
                    const std::function<bool(Item *)> &, const std::function<bool(Item *)> &) override
#else
    void renderItem(const RenderTarget &target, const RenderViewport &viewport, Item *item, int mask,
                    const UpscaleRegion &region, const WindowPaintData &) override
#endif
    {
        auto surface = qobject_cast<SurfaceItem *>(item);
        if (!surface || target.size() != upscaleSuppliedSize(surface)
            || viewport.scale() != double(upscaleSuppliedSize(surface).width()) / surface->destinationSize().width()
            || mask != Effect::PAINT_WINDOW_TRANSFORMED || region != unlimitedRegion()) {
            qFatal("Capture did not preserve the original surface's pixel mapping");
        }
        glClearColor(1, 0, 0, 1);
        glClear(GL_COLOR_BUFFER_BIT);
        ++captures;
    }

    std::unique_ptr<ImageItem> createImageItem(Item *) override
    {
        return nullptr;
    }

    int captures = 0;
};

// The messages the effect logged, counted inside the compositor, whose log a
// test cannot read: a case checks that frames which change nothing log
// nothing. Everything is passed on to the handler before this one.
static std::atomic<int> s_effectMessages{0};
static QtMessageHandler s_passOn = nullptr;

// KWin 6.6 keeps the scale a person chose apart from the one in effect, and
// applies the first; 6.3 has only the one.
template<typename Changes>
static void setScale(Changes &changes, double scale)
{
    changes.scale = scale;
    if constexpr (requires { changes.scaleSetting; }) {
        changes.scaleSetting = scale;
    }
}

static void countEffectMessage(QtMsgType type, const QMessageLogContext &context, const QString &message)
{
    if (context.category && std::strcmp(context.category, "kwin_effect_upscale") == 0) {
        ++s_effectMessages;
    }
    s_passOn(type, context, message);
}

class UpscaleTestDriver : public Effect
{
    Q_OBJECT
    Q_PROPERTY(QString status READ status)
    Q_PROPERTY(QString windows READ windows)
    // The active window's internal ID, as KWin's window picker names it.
    Q_PROPERTY(QString activeWindowId READ activeWindowId)
    Q_PROPERTY(QString captured READ captured)
    // Per window class, the frames it was drawn until the effect first
    // enlarged it, that one included: one where it was enlarged from the start.
    Q_PROPERTY(QString drawnUntilCaptured MEMBER m_drawnUntilCaptured)
    Q_PROPERTY(bool blocksScanout READ blocksDirectScanout)
    // What a test waits for before judging what a reconfiguration did to an
    // X11 window, rather than a delay that may or may not cover it.
    Q_PROPERTY(bool x11Settled READ x11Settled)
    Q_PROPERTY(int x11Judgements READ x11Judgements)
    // What the seat's pointer lock is doing, for the mouse look of a presented
    // game: "engaged", "asked" while the client has one KWin has not taken, or
    // "none".
    Q_PROPERTY(QString pointerLock READ pointerLock)
    Q_PROPERTY(QString pointerConfinement READ pointerConfinement)
    Q_PROPERTY(QString inputBounds READ inputBounds)
    // Whose decoration KWin gave the pointer, by the class of the window it
    // hovers, or "none": KWin shows that decoration's cursor while it has one.
    Q_PROPERTY(QString pointerDecoration READ pointerDecoration)
    // How much the effect keeps per window and per program; see UpscaleEffect::records().
    Q_PROPERTY(QString records READ records)
    Q_PROPERTY(int effectMessages READ effectMessages)

public:
    UpscaleTestDriver()
    {
        const EGLDisplay display = eglGetPlatformDisplayEXT(EGL_PLATFORM_SURFACELESS_MESA, EGL_DEFAULT_DISPLAY, nullptr);
        m_display = createEglDisplay<EglDisplay>(display);
        if (!m_display) {
            qFatal("Cannot create test EGL display");
        }
        m_context = createEglContext<EglContext>(m_display.get());
        if (!m_context) {
            qFatal("Cannot create test EGL context");
        }
        s_passOn = qInstallMessageHandler(countEffectMessage);
        m_effect = std::make_unique<UpscaleEffect>(&m_renderer);
        m_texture = allocateFloatTexture(QSize(128, 128));
        if (!m_texture) {
            qFatal("Cannot allocate test destination");
        }
        m_framebuffer = std::make_unique<GLFramebuffer>(m_texture.get());
        if (!m_framebuffer->valid()) {
            qFatal("Invalid test framebuffer");
        }
        if (input()) {
            input()->addInputDevice(&m_pointer);
            input()->addInputDevice(&m_touch);
        }
        auto poll = new QTimer(this);
        connect(poll, &QTimer::timeout, this, &UpscaleTestDriver::movePointer);
        connect(poll, &QTimer::timeout, this, &UpscaleTestDriver::click);
        connect(poll, &QTimer::timeout, this, [this]() {
            if (const std::optional<QByteArray> request = takeRequest(QStringLiteral("upscale-test-touch"))) {
                m_touch.perform(*request);
            }
        });
        poll->start(50);
    }

    ~UpscaleTestDriver() override
    {
        qInstallMessageHandler(s_passOn);
        if (input()) {
            input()->removeInputDevice(&m_touch);
            input()->removeInputDevice(&m_pointer);
        }
        m_context->makeCurrent();
        m_effect.reset();
        m_framebuffer.reset();
        m_texture.reset();
        m_context.reset();
        m_display.reset();
    }

    QString status() const
    {
        return m_effect->status();
    }

    bool x11Settled() const
    {
        return m_effect->x11RequestsSettled();
    }

    int x11Judgements() const
    {
        return m_effect->x11Judgements();
    }

    int effectMessages() const
    {
        return s_effectMessages;
    }

    QString records() const
    {
        return m_effect->records();
    }

    QString captured() const
    {
        return m_captured.join(QLatin1Char(','));
    }

    QString activeWindowId() const
    {
        EffectWindow *window = effects->activeWindow();
        return window && window->window() ? window->window()->internalId().toString() : QString();
    }

    QString windows() const
    {
        QString result;
        QDebug output(&result);
        for (EffectWindow *window : effects->stackingOrder()) {
            const Window *internal = window->window();
            SurfaceItem *surface = window->windowItem()->surfaceItem();
            // Label the geometries. Which type each accessor returns differs
            // between supported KWin versions, and so does whether a
            // fullscreen X11 window reports no border, so a test that anchored
            // on the fields around them would pin KWin's business, not ours.
            output << internal->resourceClass() << internal->resourceName()
                   << internal->isNormalWindow() << internal->noBorder()
                   << "frame" << window->frameGeometry()
                   << "screen" << window->screen()->geometryF();
            if (surface) {
                output << surface->bufferSize() << surface->destinationSize();
            }
        }
        return result;
    }

    void reconfigure(ReconfigureFlags flags) override
    {
        m_captured.clear();
        m_drawn.clear();
        m_drawnUntilCaptured.clear();
        m_context->makeCurrent();
        // Only a paint pass sees the render target's colour description, so a
        // test cannot reach one through the effect's own settings.
        const KSharedConfig::Ptr config = KSharedConfig::openConfig(QStringLiteral("kwinrc"));
        const KConfigGroup group(config, QStringLiteral("Effect-upscale-test"));
        m_unsupportedColors = group.readEntry("UnsupportedColors", false);
        if (group.hasKey("DisabledOutput")) {
            // Switches one output off, or every output back on with -1, the
            // way System Settings does. To a client that is its screen going
            // away: KWin withdraws the output's global, and only the output
            // object outlives it, which an unplug would take as well. The
            // effect is not reconfigured, so it meets the output change alone.
            const int disabled = group.readEntry("DisabledOutput", -1);
            OutputConfiguration configuration;
            const auto outputs = kwinApp()->outputBackend()->outputs();
            for (int index = 0; index < outputs.size(); ++index) {
                configuration.changeSet(outputs.at(index))->enabled = index != disabled;
            }
            workspace()->applyOutputConfiguration(configuration);
            return;
        }
        if (group.hasKey("OutputScale")) {
            // Gives every output this scale, the way System Settings does,
            // again without reconfiguring the effect.
            OutputConfiguration configuration;
            const auto outputs = kwinApp()->outputBackend()->outputs();
            for (auto *output : outputs) {
                setScale(*configuration.changeSet(output), group.readEntry("OutputScale", 1.0));
            }
            workspace()->applyOutputConfiguration(configuration);
            return;
        }
        if (group.readEntry("ColorsOnly", false)) {
            // Model an output colour change without reconfiguring the effect;
            // otherwise its unconditional reset would hide stale refusals.
            // The same signal under the two names KWin has given it. The
            // plugin already chooses between them; a test driver that named
            // only one would not build wherever the other is current.
#if UPSCALE_REGION_API
            Q_EMIT effects->activeScreen()->blendingColorChanged();
#else
            Q_EMIT effects->activeScreen()->colorDescriptionChanged();
#endif
            effects->addRepaintFull();
            return;
        }
        m_effect->reconfigure(flags);
    }

    void movePointer()
    {
        QFile request(QString::fromLocal8Bit(qgetenv("XDG_RUNTIME_DIR")) + QStringLiteral("/upscale-test-pointer"));
        if (!request.exists() || !request.open(QIODevice::ReadOnly)) {
            return;
        }
        const QList<QByteArray> fields = request.readAll().simplified().split(' ');
        request.close();
        request.remove();
        if (fields.size() == 2) {
            m_pointer.move(QPointF(fields.at(0).toDouble(), fields.at(1).toDouble()));
        } else if (fields.size() == 3 && fields.at(0) == "by") {
            m_pointer.moveBy(QPointF(fields.at(1).toDouble(), fields.at(2).toDouble()));
        }
    }

    QString inputBounds() const
    {
        EffectWindow *window = effects->activeWindow();
        SurfaceInterface *surface = window ? window->window()->surface() : nullptr;
        if (!surface) {
            return QStringLiteral("none");
        }
        const QRectF bounds = UpscaleRectF(surface->input().boundingRect());
        return QStringLiteral("%1,%2,%3,%4").arg(bounds.x()).arg(bounds.y()).arg(bounds.width()).arg(bounds.height());
    }

    QString pointerDecoration() const
    {
        // KWin gives the pointer only to the decoration of the window it hovers.
        Window *hover = input() ? input()->pointer()->hover() : nullptr;
        return hover && input()->pointer()->decoration() ? hover->resourceClass() : QStringLiteral("none");
    }

    QString pointerLock() const
    {
        SurfaceInterface *surface = waylandServer() ? waylandServer()->seat()->focusedPointerSurface() : nullptr;
        LockedPointerV1Interface *lock = surface ? surface->lockedPointer() : nullptr;
        if (!lock) {
            return QStringLiteral("none");
        }
        return lock->isLocked() ? QStringLiteral("engaged") : QStringLiteral("asked");
    }

    // The same for a confinement, as a game under Wine asks for one.
    QString pointerConfinement() const
    {
        SurfaceInterface *surface = waylandServer() ? waylandServer()->seat()->focusedPointerSurface() : nullptr;
        ConfinedPointerV1Interface *confinement = surface ? surface->confinedPointer() : nullptr;
        if (!confinement) {
            return QStringLiteral("none");
        }
        return confinement->isConfined() ? QStringLiteral("engaged") : QStringLiteral("asked");
    }

    // "<x> <y>": a left click there, through KWin's input like the pointer
    // motion above.
    void click()
    {
        const std::optional<QByteArray> request = takeRequest(QStringLiteral("upscale-test-click"));
        const QList<QByteArray> fields = request ? request->simplified().split(' ') : QList<QByteArray>();
        if (fields.size() == 2) {
            m_pointer.click(QPointF(fields.at(0).toDouble(), fields.at(1).toDouble()));
        }
    }

    static std::optional<QByteArray> takeRequest(const QString &name)
    {
        QFile request(QString::fromLocal8Bit(qgetenv("XDG_RUNTIME_DIR")) + QLatin1Char('/') + name);
        if (!request.exists() || !request.open(QIODevice::ReadOnly)) {
            return std::nullopt;
        }
        const QByteArray contents = request.readAll();
        request.close();
        request.remove();
        return contents;
    }

    int requestedEffectChainPosition() const override
    {
        return m_effect->requestedEffectChainPosition();
    }

    bool blocksDirectScanout() const override
    {
        return m_effect->blocksDirectScanout();
    }

    // What the effect adds to a frame's preparation, without its own taking
    // of the view's renderer, which would replace the capture renderer.
#if UPSCALE_PREPAINT_PRESENT_TIME
    void prePaintScreen(ScreenPrePaintData &data, std::chrono::milliseconds presentTime) override
    {
        m_effect->preparePaintArea(data);
        effects->prePaintScreen(data, presentTime);
    }
#else
    void prePaintScreen(ScreenPrePaintData &data) override
    {
        m_effect->preparePaintArea(data);
        effects->prePaintScreen(data);
    }
#endif

    void paintScreen(const RenderTarget &target, const RenderViewport &viewport, int mask,
                     const UpscaleRegion &region, UpscaleOutput *screen) override
    {
        // Continue the real QPainter scene once, with a current offscreen GL
        // target for the injected scaler and the diagnostic display. Keep one
        // streaming-buffer frame around the entire screen, including the OSD.
        // Asked here, before the effect's own paint begins, because that is
        // where KWin asks. Asked from drawWindow instead, inside the effect's
        // paint, it used to prepare resolution requests as a side effect of
        // candidate lookup. Keep activation outside the paint so the test
        // exercises the effect's explicit frame preparation.
        m_active = m_effect->isActive();
        m_context->makeCurrent();
        GLFramebuffer::pushFramebuffer(m_framebuffer.get());
        GLVertexBuffer::streamingBuffer()->beginFrame();
        m_effect->paintScreen(target, viewport, mask, region, screen);
        GLVertexBuffer::streamingBuffer()->endOfFrame();
        GLFramebuffer::popFramebuffer();
    }

    void drawWindow(const RenderTarget &target, const RenderViewport &viewport, EffectWindow *window,
                    int mask, const UpscaleRegion &region, WindowPaintData &data) override
    {
        ++m_drawn[window->window()->resourceClass()];
        m_context->makeCurrent();
        if (m_active) {
            // A zero luminance range is a colour description no transfer
            // function can be decoded from, standing in for an output whose
            // colour handling this effect does not support: the first one.
#if UPSCALE_REGION_API
            const auto colors = m_unsupportedColors && window->screen() == effects->screens().constFirst()
                ? ColorDescription::sRGB->withTransferFunction(TransferFunction(TransferFunction::gamma22, 100, 100))
                : ColorDescription::sRGB;
#else
            const ColorDescription colors = m_unsupportedColors && window->screen() == effects->screens().constFirst()
                ? ColorDescription::sRGB.withTransferFunction(TransferFunction(TransferFunction::gamma22, 100, 100))
                : ColorDescription::sRGB;
#endif
            const RenderTarget offscreen(m_framebuffer.get(), colors);
            // At the picture's own corner, which bars move away from the
            // output's, so that the pixel read below is one of the picture.
            const UpscalePicture placed = upscalePictureOf(window);
            // At the output's scale, too, or every pass on a scaled desktop
            // would be one the effect rightly hands back.
            const double scale = window->screen()->scale();
            const QPointF corner = window->screen()->geometryF().topLeft() + QPointF(placed.x, placed.y) / scale;
            const RenderViewport offscreenViewport = captureViewport(UpscaleRectF(corner, QSizeF(128, 128) / scale), scale, offscreen);
            GLFramebuffer::pushFramebuffer(m_framebuffer.get());
            glClearColor(0, 0, 0, 0);
            glClear(GL_COLOR_BUFFER_BIT);
            const int previous = m_renderer.captures;
            m_effect->drawWindow(offscreen, offscreenViewport, window, mask, region, data);
            if (m_renderer.captures > previous) {
                const QString identity = window->window()->resourceClass();
                if (!m_captured.contains(identity)) {
                    m_captured.append(identity);
                    m_drawnUntilCaptured += identity + QLatin1Char(':') + QString::number(m_drawn.value(identity)) + QLatin1Char(' ');
                }
                std::array<float, 4> pixel;
                glReadPixels(64, 64, 1, 1, GL_RGBA, GL_FLOAT, pixel.data());
                if (std::abs(pixel[0] - 1) > 0.001 || std::abs(pixel[1]) > 0.001 || std::abs(pixel[2]) > 0.001 || pixel[3] != 1) {
                    qFatal("Effect did not preserve the captured red pixel");
                }
            }
            GLFramebuffer::popFramebuffer();
            effects->drawWindow(target, viewport, window, mask, region, data);
        } else {
            // The real effect must continue the QPainter chain when disabled,
            // native-sized, transparent, windowed or otherwise ineligible.
            m_effect->drawWindow(target, viewport, window, mask, region, data);
        }
    }

private:
    CaptureRenderer m_renderer;
    bool m_active = false;
    TestPointer m_pointer;
    TestTouch m_touch;
    bool m_unsupportedColors = false;
    std::unique_ptr<EglDisplay> m_display;
    QStringList m_captured;
    QHash<QString, int> m_drawn;
    QString m_drawnUntilCaptured;
    std::shared_ptr<EglContext> m_context;
    std::unique_ptr<UpscaleEffect> m_effect;
    std::unique_ptr<GLTexture> m_texture;
    std::unique_ptr<GLFramebuffer> m_framebuffer;
};

KWIN_EFFECT_FACTORY(UpscaleTestDriver, "effect_driver.json")

} // namespace KWin

#include "effect_driver.moc"
