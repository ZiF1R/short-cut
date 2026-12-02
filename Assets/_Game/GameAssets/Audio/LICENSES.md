# Audio sources & licenses

Весь аудиоконтент проекта — CC0 (public domain), атрибуция не обязательна,
но приводим источники для истории.

## Music

| файл | трек | автор | источник |
|---|---|---|---|
| `Music/Theme_Menu.wav` | "Title Screen" из Retro Game Music Pack | Juhani Junkala | https://opengameart.org/content/5-chiptunes-action (CC0) |
| `Music/Theme_Level.ogg` | "The Gears of Progress" | section31 | https://opengameart.org/content/the-gears-of-progress (CC0) |

## SFX (Kenney, CC0 — https://kenney.nl)

| файл | пак | файл-источник |
|---|---|---|
| `SFX/sfx_ui_click.ogg` | Interface Sounds | click_002.ogg |
| `SFX/sfx_ui_slider.ogg` | Interface Sounds | tick_001.ogg |
| `SFX/sfx_move_slide.ogg` | Digital Audio | phaseJump4.ogg |
| `SFX/sfx_wall_hit.ogg` | Impact Sounds | impactTin_medium_000.ogg |
| `SFX/sfx_death.ogg` | Digital Audio | zap1.ogg |
| `SFX/sfx_finish.ogg` | Digital Audio | powerUp3.ogg |
| `SFX/sfx_win.ogg` | Music Jingles (8-Bit) | jingles_NES00.ogg |

## Назначение (AudioManager.Sfx)

- UiClick — все кнопки (меню, Restart/Menu, RESET, MENU финального экрана)
- UiSlider — тики слайдеров громкости (кулдаун 0.09 с)
- MoveSlide — старт слайда игрока (лёгкая вариация питча)
- WallHit — упор игрока в стену (вариация питча)
- Death — короткое замыкание (смерть)
- Finish — финиш уровня
- Win — пройдена вся игра (финальный экран)

Музыка переключается в `AudioManager.OnSceneLoaded`: сцена `Level_*` →
`Theme_Level`, всё остальное (меню) → `Theme_Menu`.
