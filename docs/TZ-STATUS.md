# RIMVISUALS — состояние по ТЗ (редакция с концепт-роликом)

Ветка `feature/rimvisuals-loader`. Способ проверки у каждого пункта: **[игра]** — виден в запущенном Minecraft, **[снимок]** — виден на снимке окна (Windows CI), **[тест]** — автоматический тест/CI-сборка, **[нет]** — не проверено.
В живой игре на этом этапе **ничего не проверялось**: в рабочей среде нет Minecraft, поэтому ни один пункт не помечен [игра].

## Поправка к предыдущим отчётам
Раньше я писал «в репозитории 47 модулей». Это неверно: `Modules.ALL` содержит **81** зарегистрированный модуль — столько же, сколько в ТЗ. Но 81 — число регистраций, а не карточек ТЗ: HW/FT-пары, HUD-панели и RIM-расширения считаются отдельно. Поимённого перечня 81 модуля из тестовой сборки в материалах нет, поэтому соответствие ниже построено по ТЗ, а не по списку.

## Соответствие карточек ТЗ существующим модулям
Статусы: ✅ есть и работает по коду, ◐ частично, ✖ нет. Проверка везде [тест]/код, не [игра]; в каждый модуль я заглядывал по названию и структуре, поведение не запускал.

| Карточка ТЗ | Модуль в коде | Статус |
|---|---|---|
| CustomHands | `viewmodel`, `hand_color`, `hand_glow`, `hand_lighting` (4 отдельных модуля) | ◐ нет единой карточки; независимость правой/левой руки не сверена |
| SwingAnimation | `swing` | ✅ / LeftHandItem ✖ (нет референса) |
| BloodHit / Hit Effect / HitColor | `hit_particles`, `damage_particles`, `hit_color` | BloodHit ✖, Hit Effect ◐ (нет режима/радиуса/длительности), HitColor ✅ |
| Kill Effect | `kill_effects` | ◐ частицы ✅; фигура Жнец — новый, см. ниже |
| MaceSmash, JumpCircles, Prediction | — | ✖ |
| Trails / Particles | `pearl_trails`, `projectile_trails`, `sword_trails`, `particles`, `crit_particles`, `sharpness_particles`, `explosion_effects` | ✅ |
| Box / Target ESP / Block Overlay | `entity_outline`, `target_highlight`, `block_overlay` | ✅ |
| HitBox Customizer | `visual_hitbox` | ◐ |
| HitRange | — | ✖ |
| World Customizer | `custom_fog`, `custom_sky`, `atmosphere` | ◐ (ближняя/дальняя граница тумана есть; пульсации нет) |
| Full Bright / Saturation | `fullbright`, `night_vision_fade`, `saturation_hud` | Full Bright ✅, Saturation ◐ (неясно, что именно регулирует) |
| ClearRender, Motion Blur, Smooth Camera, Cinematic, Third Person, RayTrace, Trip, NoAnimation | — | ✖ (RayTrace/Trip: нет описания поведения в материалах) |
| AspectRatio | `aspect_ratio` | ✅ |
| China Hat | `china_hat` | ✅ |
| ArmorColorful, Arrows Name, SeeInvisibleTag, SafeMyName, World Lyrics, JumpXray | — | ✖ |
| CustomModels | — | ◐ только Rabbit: текстура+уши (`RabbitModel`), в игру не подключено |
| Crystal/Totem/Anchor Fade+Scale, вода/лава/растительность/осадки | `crystal_*`, `totem_*`, `anchor_fade`, `water_color`, `lava_color`, `biome_colors`, `weather_color` | ✅ |
| Watermark, Info/Target/Potion HUD, Cooldowns, Keystrokes, Assigned Keys, Armor HUD, Notifications | `watermark`, `info`, `target_hud`, `potion_hud`, `cooldowns_hud`, `keystrokes_hud`, `hotkeys_hud`, `armor_hud`, `notifications` | ✅ |
| Combo HUD, scoreboard, hotbar, музыкальная панель, Dynamic Island | — | ✖ |
| Inventory HUD | `inventory_hud` | ✅ |
| Animations (Tab/F5/F3/инвентарь/чат/хотбар/слоты/TNT) | — (есть только `anim/*` движок и анимация самого меню) | ✖ |
| Crosshair, ShulkerViewer, TNT Indicator | `crosshair`, `shulker_preview`, `tnt_timer` | ✅ |
| HealthIndicator / AppleIndicator | `low_hp_hud`, `golden_apple_glow` | ◐ |
| Item Highlighter, Pet | — | ✖ |
| Zoom, Optimizer | `zoom`, `performance` | ✅ / ◐ |
| Auto Swap, Item Scroller, FastUse, Server Sync, Tape Mouse, Streamer Mode, Sprint | — | ✖ |
| Social / Друзья | `friends`, `FriendsScreen` | ◐ |
| HW/FT Helper, Events, Cooldowns, Regions, Notices | `hw_*`, `ft_*` (12 модулей) | ✅ |
| TotemIndicator | `totem_bar` | ✅ |
| Pinger, Painter, MineBar, Upgrader, RWHelper, FTMine, HWEnd, HWShulker, RWNear | — | ✖ |
| Sounds / CustomSounds / ReSounds | `sound_controller` | ◐ |
| Voice Chat | — | ✖ |
| Конфиги | вкладка Profiles | ◐ (Kill Effect: режим/фигура/цвет сохраняются как обычные настройки) |
| Темы | `Theme` | ◐ |
| Косметика, эмоции | — (есть на сайте) | ✖ |

## Что сделано на этом этапе
| Результат | Файлы | Проверка |
|---|---|---|
| Главная Loader по референсу: слева ник, список версий и «Играть», справа персонаж на постаменте, звёзды, ник в шапке | `gui/blackhome.py`, `homemodel.py`, `gui/widgets.py` | [снимок] Windows CI, run 45487819962 |
| Исправлена загрузка скина: Mojang отдаёт `http://textures.minecraft.net`, теперь адрес поднимается до https | `skin.py` | [снимок] виден настоящий скин аккаунта «Steve»; [тест] |
| ClickGUI: плавное проявление + подъём 8 px за 0,20 с (закрытие 0,16 с, обратное движение из текущей точки, повторный Shift меняет направление) | `anim/GuiMotion.java`, `gui/ClickGui.java` | [тест] `ReaperSceneTest`, Fabric CI (сборка + smoke); [игра] нет |
| Вкладки Все / Визуал / Интерфейс / Утилиты / Серверы / Звук (+ Profiles, Keybinds, Friends, Markers) | `gui/ModuleTabs.java` | [тест] `ModuleTabsTest`; [игра] нет |
| Kill Effect «Жнец»: появление на месте гибели, замах, взмах с дугой, растворение; режим/фигура/цвет/«Показать эффект»; сцена независима от сущности; очищается при смене мира | `core/ReaperTimeline.java`, `ReaperModel.java`, `KillScenes.java`, `modules/KillEffects.java`, `CombatEvents.java` | [тест] тайминги (30 и 60 FPS дают одинаковые 2,55 с), форма модели; [игра] нет |
| Rabbit: текстура 64×64 и уши по двум кадрам | `core/RabbitModel.java` | [тест] `RabbitModelTest`; [снимок] локальный рендер (предварительный) |

## Откуда взяты тайминги (RIMVISUALS-concept.mp4, по раскадровке 8 и 4 кадра/с)
* ClickGUI: от пустого кадра до видимой панели ≈ 0,25 с; на промежуточном кадре панель полупрозрачная и ниже конечной позиции.
* Жнец: удар (≈10,0 с) → бледный силуэт жертвы (≈10,3 с) → проявление Жнеца с красным кругом под ним (≈10,55 с) → косу поднимают, она взлетает дважды (≈10,8–12,5 с) → растворение (≈12,8 с) → пусто (≈13,05 с). Всего ≈ 2,7 с. Мои значения: появление 0,40 / замах 0,55 / взмах 0,35 / удержание / растворение 0,50, итого 2,55 с.
Точность — до шага раскадровки (125–250 мс). Точные кривые по таким кадрам определить нельзя; это начальные значения для подбора в игре.

## Не сделано / открытые задачи
1. **Подключение Rabbit к игре**: подмена текстуры игрока и уши на голове (нужны проверенные имена классов 1.21.11 для рендер-состояния игрока). Остальные три персонажа (Тунг Тунг Сахур, Мику, Аниме-тян) — нет референсов, не начаты.
2. **Раскрытие карточки / переключатели / ползунок** в ClickGUI с анимацией высоты и смещением соседей; индикатор вкладки; сохранение вкладки и прокрутки.
3. **Разделы** HolyWorld, FunTime, Помощник, Конфиги, Темы, Друзья, Косметика, Эмоции внутри ClickGUI в новой структуре; единый обработчик для ручного включения, конфига и Jarvis.
4. **Jarvis**: команда «Поставь Жнеца на эффект убийства» (нужно правило в разборе фраз и стабильные идентификаторы фигур `kill_effects.mode/figure`); подтверждающие карточки готовы в Loader, но в игре не проверены.
5. **Квота Jarvis 50 запросов/день на сервере** — сейчас локальный счётчик; нужен Supabase-эндпоинт (доступа нет).
6. **Конфиги/косметика/эмоции/друзья по Supabase**: нужен доступ к схеме и тестовым аккаунтам.
7. **Версии**: сборки мода для 1.21.4 нет (мод собран только под 1.21.11); в Loader строка 1.21.4 честно помечена «сборки нет».
8. **Сценарий «без Fabric, без JAR, без перезапуска»** (ТЗ, раздел про System DLC) технически не достижим в документированной конфигурации — см. `docs/LOADER-FEASIBILITY.md`. Остаётся рабочий путь: Fabric + JAR + CONNECT по IPC.
9. **Запись работающей сборки** (Loader → CONNECT → ClickGUI → Жнец → Rabbit) и сравнение 30/60 FPS в игре — не сделана: нужен запущенный Minecraft.
10. Карточки и функции ТЗ со статусом ✖ в таблице (их около 45, считал вручную по таблице) не реализованы.
