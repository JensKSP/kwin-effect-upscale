/*
    SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

#pragma once

#include "compatibility.h"

#include "compositor.h"
#include "effect/effecthandler.h"
#include "scene/workspacescene.h"

namespace KWin
{

// Outside a paint pass there is no window device. Where EffectsHandler no
// longer supplies the compositor's OpenGL context, ask the primary renderer.
// A renderer without an OpenGL context cannot run the effect.
template<typename Handler, typename CompositorType = Compositor>
inline auto upscaleOpenGLContext(Handler *handler)
{
    if constexpr (requires { handler->openglContext(); }) {
        return handler->isOpenGLCompositing() ? handler->openglContext() : nullptr;
    } else {
        const auto compositor = CompositorType::self();
        const auto device = compositor ? compositor->primaryDevice() : nullptr;
        const auto renderer = device ? handler->scene()->renderer(device) : nullptr;
        return renderer ? renderer->context() : nullptr;
    }
}

template<typename Handler>
inline bool makeUpscaleContextCurrent(Handler *handler)
{
    if constexpr (requires { handler->makeOpenGLContextCurrent(); }) {
        return handler->makeOpenGLContextCurrent();
    } else {
        const auto context = upscaleOpenGLContext(handler);
        return context && context->makeCurrent();
    }
}

} // namespace KWin
