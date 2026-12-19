/*
    SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

// What the effect found it cannot draw, while drawing it: a window on an
// output whose colours it does not support or, where a texture or a framebuffer
// cannot be had, any window. KWin draws those from then on, and no frame tries
// in vain: the first holds until the output changes, the other until the
// settings are applied again.

#include "upscale.h"

#include "filtertext.h"
#include "scaler.h"
#include "waylandscale.h"

#include "effect/effecthandler.h"
#include "effect/effectwindow.h"

#include <QLoggingCategory>
#include <QTimer>

#include <algorithm>

Q_DECLARE_LOGGING_CATEGORY(KWIN_UPSCALE)

namespace KWin
{

bool UpscaleEffect::colorsRefused(EffectWindow *window) const
{
    return std::ranges::any_of(m_unsupportedColors, [window](const ColorRefusal &refusal) {
        return refusal.window == window && refusal.output == window->screen();
    });
}

bool UpscaleEffect::cannotDraw(EffectWindow *window) const
{
    return m_failed || colorsRefused(window);
}

// Why a window that is not eligible is not. One whose output's colours are not
// supported gets its size back, and what is wrong with that size is not why it
// is not scaled, nor why Auto no longer asks it for a smaller buffer.
UpscaleRefusal UpscaleEffect::refusalOf(EffectWindow *window) const
{
    const bool colors = colorsRefused(window) && upscaleWindowAwaitingBuffer(window->screen()) == window;
    return colors ? UpscaleRefusal::UnsupportedColors : windowRefusal(window);
}

// The picture drawn over an output, which the pointer follows, and the smaller
// size Auto asked for, without which the window would stay in a corner. The
// effect may have no window left, and KWin then calls none of the paint hooks
// that would see to either. This one runs while KWin paints, so the window's
// size changes only once that is done.
void UpscaleEffect::giveBackWhatCannotBeDrawn(UpscaleOutput *output)
{
    m_drawnOver.remove(output);
    QTimer::singleShot(0, this, [this, output = QPointer<UpscaleOutput>(output)]() {
        if (output) {
            m_waylandScale->releaseOthers(output, nullptr);
        }
    });
    m_frame.valid = false;
    effects->addRepaintFull();
}

// Unlike the conditions asked before drawing, this one follows the output's
// colour setup and will hold for every frame of this window. Remembering it
// takes the effect out of the active set, so the output is not held in
// composition for a frame that will be handed back to KWin anyway. Other
// windows remain independent.
void UpscaleEffect::rememberUnsupportedColors(EffectWindow *window)
{
    m_unsupportedColors.append({window, window->screen()});
    giveBackWhatCannotBeDrawn(window->screen());
}

// What was refused on @p output, for a window that is gone or on an output that
// is. Both are remembered by pointer, which is cleared then; the entry is not.
void UpscaleEffect::forgetUnsupportedColors(UpscaleOutput *output)
{
    m_unsupportedColors.removeIf([output](const ColorRefusal &refusal) {
        return !refusal.window || !refusal.output || refusal.output == output;
    });
}

// What drew a window, for its status. The log names a filter the driver refuses
// a program of when nearest neighbour first takes its place, not every frame.
void UpscaleEffect::rememberRendered(EffectWindow *window, const Rendered &rendered)
{
    if (rendered.filter != rendered.chosen && !m_refusedFilters.contains(rendered.chosen)) {
        m_refusedFilters.append(rendered.chosen);
        qCWarning(KWIN_UPSCALE) << "a shader of scaling filter" << upscaleFilterKey(rendered.chosen)
                                << "was refused; nearest neighbour draws" << window->windowClass() << "instead";
    }
    m_renderedInputs.insert(window, rendered);
}

// A failed allocation must not leave a blank frame or keep blocking scanout.
// Retry only after a reconfiguration.
void UpscaleEffect::rememberFailure()
{
    qCWarning(KWIN_UPSCALE, "texture or framebuffer failure; using normal rendering until reconfiguration");
    m_failed = true;
    m_scaler.reset();
    const QList<UpscaleOutput *> outputs = effects->screens();
    for (UpscaleOutput *output : outputs) {
        giveBackWhatCannotBeDrawn(output);
    }
}

} // namespace KWin
