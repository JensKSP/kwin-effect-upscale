/*
    SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

#pragma once

#include "compatibility.h"

#include <memory>
#include <utility>

namespace KWin
{

// A window can be drawn on another device before its old resources are
// released. KWin refuses to delete GL objects in the wrong context. Keep the
// creating context alive and restore the caller's context after deletion.
template<typename T>
class UpscaleGLResource
{
public:
    ~UpscaleGLResource()
    {
        reset();
    }

    void adopt(std::unique_ptr<T> resource)
    {
        Q_ASSERT(!m_resource);
#if UPSCALE_RENDER_DEVICE_API
        if (resource && EglContext::currentContext()) {
            m_context = EglContext::currentContext()->shared_from_this();
        }
#endif
        m_resource = std::move(resource);
    }

    explicit operator bool() const
    {
        return bool(m_resource);
    }

    T *operator->() const
    {
        return m_resource.get();
    }

    bool isCurrent() const
    {
#if UPSCALE_RENDER_DEVICE_API
        return !m_context || m_context.get() == EglContext::currentContext();
#else
        return true;
#endif
    }

    bool reset()
    {
#if UPSCALE_RENDER_DEVICE_API
        if (!isCurrent()) {
            EglContext *previous = EglContext::currentContext();
            // After a GPU reset the context itself may be lost. KWin's
            // wrappers then discard the handles without deleting GL names
            // from the other context. Tell the caller to stop drawing.
            const bool current = m_context->makeCurrent();
            m_resource.reset();
            if (!previous && current) {
                m_context->doneCurrent();
            }
            // Dropping the last reference can itself change the context.
            m_context.reset();
            return (!previous || previous->makeCurrent()) && current;
        }
#endif
        m_resource.reset();
#if UPSCALE_RENDER_DEVICE_API
        m_context.reset();
#endif
        return true;
    }

private:
#if UPSCALE_RENDER_DEVICE_API
    std::shared_ptr<EglContext> m_context;
#endif
    std::unique_ptr<T> m_resource;
};

} // namespace KWin
