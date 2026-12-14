/*
    SPDX-FileCopyrightText: 2026 Jens Koehler <kwin-effect-upscale@koehler-speyer.de>

    SPDX-License-Identifier: GPL-2.0-or-later
*/

#pragma once

namespace KWin
{

// KConfig 6.33 split sync() into immediate and deferred writes. A reload or
// another process reading the file must see the changes as soon as we return.
template<typename Config>
bool upscaleSyncConfig(Config &config)
{
    if constexpr (requires { config.syncNow(); }) {
        return config.syncNow();
    } else {
        return config.sync();
    }
}

} // namespace KWin
