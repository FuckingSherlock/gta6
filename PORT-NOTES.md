# GTA VI порт (Xbox Series → Windows) — база знаний

Обновлено: 2026-12-06. Машина: RTX 5070 12 ГБ, 32 ГБ RAM, Win11 25H2 (build 26200), монитор 2560x1440.

## Суть сцены

- Игра: консольный билд GTA VI для Xbox Series. `F:\Games\GTA6\game_scarlett_master.exe` + `.rpf`-архивы (+ данные на `G:\pack\...`). ПК-версии GTA VI не существует.
- «Раннеры» — HLE-эмуляторы Xbox Series для Windows: код игры крутится нативно, консольная ОС и графика транслируются на лету в Windows/D3D12.
- Рейтинг всех сборок: **portwatch-vi.xyz**. API: `https://portwatch-vi.xyz/data/community.json` (зеркало: raw.githubusercontent.com/4lwayz/portwatch-vi/main/data/community.json). Полезные поля: `builds.<id>.lab.score`, `modes.off.fps`, `byVendor.NVIDIA.{fps,reports}` (выборка!), `features.water`, `crashesPerHour`, `gta.{ramGb,vramGb}`.
- Генеалогия: **VIctory** (Marvisak) → форки: ReVIctory (AMD RDNA4), Darner (быв. VIctory-NVIDIA; с 26.11.2026 построен поверх foxhound), foxhound (readmet3xt-lab), **larp/CNF** (Community Enhanced Fork), VIctory-xmem, ReVictory-RDNA3 и десятки других. XCL, Leila, Mandy — отдельные реализации той же идеи.

## Раннеры на этой машине

### Larp (CNF) — основной, выбран по рейтингу

- Папка: `F:\Games\Larp`, v1.1.6 windows-nvidia-FULL. Репо: github.com/gamingwithhomie/larp (зеркало codeberg.org/gamingwithhomie/larp), релизы почти ежедневно, доки в `docs/` репо.
- Portwatch: **score 88.3** (топ с отрывом ~10 очков), **NVIDIA 26.5 fps** (58 отчётов), **RAM 18 ГБ**, вода 84%, краши 1.42/ч (главный минус).
- Запуск: `series-s.cmd` (для 12 ГБ VRAM) = `powershell bin\launch.ps1 -SeriesS`. `series-x.cmd` — для 16+ ГБ.
- Настройки:
  - `Larp\options.ini` — **лок натива + внешний фреймген Lossless Scaling — рецепт юзера (лучший по стабильности)**: `frame_rate = 40` с 06.12 (эволюция: 60→30→40; larp's внутренний FG OFF, двойной FG не включать). Монитор **165 Гц**. Правило: множитель LS должен быть ЦЕЛЫМ (30×2=60 ок; «80» при нативе 30 = 2.67x → артефакты-«облака» вокруг модели на поворотах; 40×2=80 чисто; дальше 40×3=120). LS `flow scale` у юзера 70 — это масштаб разрешения оптического потока LSFG: выше = точнее движение/меньше артефакты, ниже = дешевле для GPU. Лог: тяжёлые сцены при капе 60 не держали 40 (33–47 мс/кадр) — если рваность вернётся в жирных зонах, откат на 30. Стата в логе «N fps» = натив (доказано FG-off окном 05:25). `stream_budget` — default.
  - `Larp\bin\launch.ps1` — правлен: добавлен `$env:LARP_RESOLUTION = '2560x1440'` (выходное разрешение; рендер — строка Resolution в F10). ВАЖНО: launch.ps1 вычищает все `LARP_*` из окружения — перманентные env только внутри этого скрипта.
  - `Larp\controls.ini` — `keyboard_driving = 1` (в транспорте W/S = газ/тормоз; по умолчанию газ на мышке — mouse triggers), `confirm = SPACE`, `crouch = C`, `look_behind = ALT` (переехал с C), sprint=SHIFT, jump=SPACE.
  - **Мышь и камера**: по умолчанию мышь эмулирует правый стик → ощущается контроллерный разгон/кривая отклика. Включён `LARP_MOUSE_CAMERA = direct` в launch.ps1 — прямой 1:1 хук камеры (PC-стиль); Alt+мышь = временно стик (минигеймы); при провале хука сам откатывается на стик. Чувствительность: F10 → Mouse sensitivity, **[ и ]** крутят live; env `LARP_MOUSE_CAMERA_SENS`.
  - **Бинды GTA VI (гайд outputlag.com/guides/gta-6-controls)**: табы Settings-меню = **LB/RB** (= строки weapon_wheel/cover); **hold** d-pad down = camera options (не тап!); tap d-pad up = телефон; зум карты и биноклей/прицелов = триггеры RT/LT (ЛКМ/ПКМ мыши, клавиши-фоллбеки X/Z); «концентрация» = LS+RS = бинд `focus` (по умолчанию CapsLock). Колесо мыши НЕ переназначается — зашито в larp (cycle weapons/radio = dpad left/right; зум только на карте через map-mouse хук).
  - controls.ini (актуален): **weapon_wheel=TAB, cover=Q, interact=E (вернулись к стоку по просьбе юзера — табы меню снова Tab/Q)**, dpad_up=T+MOUSE4, dpad_down=DOWN+MOUSE5, confirm=SPACE, jump=SPACE, sprint=SHIFT, crouch=C, look_behind=ALT. Дубликаты клавиш допустимы и работают контекстно (confirm+jump оба на SPACE). Live-правки из F10 сохраняются в controls.ini (sensitivity, wheel_invert от пользователя).
  - **Нюанс sprint vs confirm**: оба бинда = кнопка A, но sprint (SHIFT) эмитит A всегда как зажатую кнопку геймпада, confirm (SPACE) — работает в менюшном контексте. В геймплее «A» доступна через SHIFT (sprint/handbrake), в концентрации переключение камеры = A → **SHIFT**. У юзера в GTA VI стоит пресет управления 2 (зум бинокля на dpad ↑/↓, промпты местами под дефолтную схему). ЛКМ/ПКМ в v1.1.6 непереназначаемы — зашиты как RT/LT триггеры.
  - **F5 = force on-foot mode** (штатный хоткей larp, в v1.1.6 есть): временно выключает keyboard_driving и возвращает обычные бинды в скриптовых сиденьях. ВАЖНО: keyboard_driving=1 в водительском кресле резервирует SHIFT/CTRL/SPACE — Shift/Ctrl = наклон, Space = ручник-A, их обычные бинды НЕ эмитятся. Именно поэтому в катере умер SHIFT (sprint-A = переключение камеры в концентрации). Фикс на концентрацию в транспорте: **F5 → SHIFT → F5**.
  - **Мультибинды через запятую поддерживаются** (v1.1.6): `dpad_up = T, MOUSE4`. Токены мыши: `MOUSE3/MMB`, `MOUSE4/XBUTTON1`, `MOUSE5/XBUTTON2` (заглавными); одиночные буквы — ТОЛЬКО заглавные («t» распарсится как 0x74 = F5!). Значения dpad: `dpad_up = T, MOUSE4` (телефон/зум-ин), `dpad_down = DOWN, MOUSE5` (зум-аут, hold = camera options).
  - **Ждать в v1.1.7**: коммит d2a79dd (main, после v1.1.6) — «mouse buttons fully mappable (melee alias, Mouse1/2 binds, trigger binds free LMB/RMB)»: ЛКМ/ПКМ станут биндабельными → зум можно будет переложить на них. Известный баг перекрещивания биндов из ini — issues #371, #449, #422 (активные, без фикса на 06.12; при странных кнопках проверять их).
  - **Зум-сенса**: direct-хук обходит игровую кривую зума → в прицеле сенса «огромная» при нормальном хипфайре; игровых ползунков недостаточно (они про стик). Подан feature request: **gamingwithhomie/larp#596** (zoom-aware sens: авто-скейл по FOV или отдельный ADS-множитель).
  - **Фризы в мире (после фикса пайплайнов)**: в моменты гэпов в логе «0 being made» — это НЕ пайплайны, а стриминг ассетов на детерминированных границах ячеек мира (те же точки на реке, до 2.5 с, GPU при этом почти спит). Класс проблемы — #622 texture-upload backpressure (та же семья, что поп-ин). Конфигом не лечится (stream_budget не трогать), помощь — скорость в тяжёлых точках + апстрим-фиксы. Тяжёлые зоны: ~5000 draws/frame, там штатно 31-34 fps.
  - **dstorage**: larp читает игру через DirectStorage с дедуп-кэшем распакованного (`cache\dstorage`, ~1 ГБ, cap 256 ГБ, растёт). 06.12 в логе пачка из 5 ошибок zlib-декода одного блока (offset=217273088, hr=0x8007000d, 05:27–05:31 UTC) — единичный битый блок с ретраями; наблюдать, повторится в той же сцене — репортить.
- NVIDIA-профиль: `larp.exe nv-profile --mb 2048` (нужен UAC; проверка без админа: `larp.exe nv-profile`). Установлен: shader heap 2048 MiB.
- Меню слоя: **F10** (аналог F1 у дарнера), 23 страницы, FG вкл/выкл там же. Языка меню «ru» нет.
- Сейвы: `Larp\data\7952987A\{saves,storage}` — формат Xbox-контейнера, **100% совместим с Darner/VIctory/FoxHound** (перенос = копия ОБЕИХ папок на тот же уровень вложенности; только saves без storage = «пустой профиль, начать с нуля»). Старый пустой профиль: `data\7952987A-fresh-backup`.
- Логи: `F:\Games\Larp\logs\play.log` (+`play.log.err` — то же с ANSI-цветами).
- Компилятор-фикс: `Larp\bin\d3dcompiler_47.dll` (см. «Машина»).
- Авиация: клавиатурного режима полёта НЕТ (upstream-ограничение keyboard_driving = «not aircraft») — газ на ЛКМ/ПКМ.

### Darner — прошлый основной

- `F:\Games\GTA6\darner.exe` v2026.12.04.01. GitHub `tyr0nsur/Darner` — зеркало; **канон: git.gtahub.st/TrustNo1/Darner** (issues там же, обсуждение каждого релиза — issue #499+). Релизы ежедневно.
- Portwatch: NVIDIA 20.4 fps (510 отчётов — самая большая NVIDIA-выборка), RAM 26 ГБ.
- Настройки: `%LOCALAPPDATA%\darner\darner-settings.txt` (env-стиль, применяются на старте). Стоит: `DARNER_SKIP_BINK=1`, `DARNER_COMPOSER_ASIDE=1` (SKIP_START убран по просьбе). F1 — меню, F2 — «что душит fps».
- Сейвы: `%LOCALAPPDATA%\darner\data\7952987A\`. Логи: `%LOCALAPPDATA%\darner\logs\darner-play-*.log`.
- `F:\Games\GTA6\d3dcompiler_47.dll` — фикс чёрного экрана, НЕ УДАЛЯТЬ.
- Не доиграно: вода отсутствует в точке первой лодочной миссии (спавн на сухом дне после катсцены → «катер поврежден» → фейл). Открыто: gtahub issue #664 (только скрин). Не проверены: `DARNER_LOOPS_WAVE=2`, откат на v2026.12.03.02.

### ReVIctory — тупик для NVIDIA

- Собран (victory.exe, a6b5a99) в `%LOCALAPPDATA%\AmericasLauncher\sources\revictory\target\release\`. NVIDIA ≈ 6 fps по portwatch — не использовать на этой карте.
- В runners.json лаунчера битые recommended args (`--rt`/`--no-rt` — флаги не существуют в ReVIctory, это из форка DexNom).

## AmericasLauncher

- `F:\Games\GTA6_Launcher\AmericasLauncher.exe` (github isaac-btw/AmericasLauncher). Конфиг: `%LOCALAPPDATA%\AmericasLauncher\config.json`, раннеры: `Data\runners.json`.
- Его URL'ы для Darner/FoxHound устарели (codefloe.com/TrustNo1 мёртв — проект переехал) — качать раннеры вручную с GitHub/Codeberg.
- Встроенная страница Port Status читает portwatch community.json. Larp официально встраивается в лаунчер (гайд: larp docs/setup-and-quickstart.md §5).

## Машина: критичные особенности

### d3dcompiler — причина «чёрного экрана» (главный локальный фикс)

Системный `C:\Windows\System32\d3dcompiler_47.dll` **10.0.26100.9974** (сервисный билд Win11 25H2) валится с «D3D11 Internal Compiler Error» на compose-шейдере дарнера → его fallback собирает pixel-шейдер через DXC в **SM 6.0**, а vertex остаётся в **SM 5.1** → PSO из смешанных shader models = E_INVALIDARG (0x80070057) → two-plane композер не создаётся (лог: «two-plane composer not made») → UI-план игры не показывается → **чёрный экран при живом рендере** (звук есть, fps завышенный, GPU простаивает).

**Фикс**: `d3dcompiler_47.dll` **10.0.26100.7705** из `C:\Program Files (x86)\Windows Kits\10\bin\10.0.26100.0\x64\` рядом с exe раннера (app dir первый в поиске DLL). Уже подложен в `F:\Games\GTA6\` и `F:\Games\Larp\bin\`. Репро/проверка: `fxc //nologo //T ps_5_1 //E ps compose.hlsl` (SDK-компилятор собирает, системный — падает).

### Память

- 32 ГБ RAM; pagefile ~15 ГБ (C: 2 ГБ фикс 300-30000 + G: ~13 ГБ system-managed) → commit-лимит ~46-47 ГБ. Раннеры GTA хотят 25-27 ГБ → в пике загрузки мира упор в потолок (13-14 ГБ за RAM) → трэш, 2-10 сек/кадр.
- Предлагалось: pagefile 32-48 ГБ на G: (41 ГБ свободно, NVMe, туда же G:\pack игры). **Пользователь отложил** («не сейчас»). larp с его 18 ГБ RAM проблему в основном снимает.
- Диски: C:/F: = Samsung 990 PRO (NVMe), D:/G: = Samsung 980 (NVMe), E:/H: = **HDD** (pagefile туда нельзя). Освобождение фона (~5 ГБ commit: BiglyBT, Telegram, Discord, wgc_renderer) на дарнере сильно не помогло.
- **RAM-фризы в тяжёлых сценах (подтверждено 06.12)**: упор не в свободной RAM, а в **COMMIT**: «Выделено 46,7/52,6 ГБ» (89% потолка) при 5,5 ГБ доступной RAM — потолок = RAM + размер пейджфайла, свободная RAM его не поднимает. larp **растит commit за сессию**: 21,8 → 27,5 ГБ за ~3 ч (= известный #566/#330 memory growth). Близко к потолку → аллокации на стриминг-бёрстах блокируются → мульти-секундные гэпы при спящем GPU. Лечение: перезапуск игры (сброс commit) + фиксированный пейджфайл 32–48 ГБ на G: (ждёт «да» юзера). Главный фоновый пожиратель был **Wargaming Game Center** (`D:\Games\World_of_Tanks_EU\...\wgc.exe --background`, wgc_renderer_host до 740 МБ) — убит → free RAM 1.4→4.7. По пути выключен AppCaptureEnabled (GameDVR, HKCU) — вернуть на 1, если юзер пользуется Win+Alt+R.
- **Разрешения в larp**: `LARP_RESOLUTION` = ВЫХОД (окно/свопчейн, строка Resolution в F10 показывает его); рендер ДО апскейла задаёт Upscaler mode: quality ≈ 1715x965, balanced = 1488x832, performance = 1280x720, ultra ≈ 844x475 (для выхода 2560x1440). Меняется live (контекст DLSS пересоздаётся, ~секундный фриз).

## Известные проблемы сцены (06.12.2026)

- **larp v1.1.6: фризы 0.5–4 с с GPU 0% в мире (подтверждено 06.12).** Причина — регрессия warm-старта: пайплайны, чьи блобы уже на диске, на меню ПРОПУСКАЮТСЯ (`blobs::unless_on_disk`; наш лог: `made=88634 loaded_with_blob=2685 skipped_with_blob=85949`) и создаются блокирующе при первом запросе в мире («draws and dispatches wait for every pipeline being made, however long»), каждая ~0.1 с, пачками в новых зонах → кластеры фризов каждые 10–60 с. GPU/драйвер/VRAM/пейджфайл исключены (нет TDR, нет OOM, pagefile 784 МБ из 13 ГБ). Апстрим-issue **gamingwithhomie/larp#537** (06.12.2026, те же симптомы), запрошен opt-out `LARP_WARM_ALL=1` — ещё не реализован, следить за релизами. Обходные пути:
  - Откат на **v1.0.11** (есть в releases): там все кэшированные пайплайны собираются на меню (грузится дольше), в мире 0 хитчей за 29 мин по репорту #537. Самый рабочий вариант до фикса.
  - `LARP_PIPELINE_WAIT_MS=8` **НЕ ставить**: этим хитчам не помогает (проверено в #537), а при >0 — one-time drop шейдеров BRDF/LUT/DecorationBlend на входе в мир (чёрная кожа, тёмный свет, ломаные волосы, #335) и flat water (#340).
- Darner v2026.12.04.01: вода отсутствует локально в точке первой лодочной миссии (см. выше).
- Texture pop-in — системная тема (#622 «texture-upload backpressure», то же в плейтесте #653 на RTX 5070), чинится апстримом постепенно.
- larp: краши ~1.4/час — после краша перезапуск быстрый (кэш собран).
- Смена версий раннеров: смотреть лейбл кэша в release-нотах larp (NONE/PARTIAL/FULL — FULL = полная пересборка шейдеров, первый запуск долгий).
- Стартовые ролики: larp `LARP_SKIP_INTRO=1` (или F10/launch.ps1), darner `DARNER_SKIP_BINK=1`.

## Быстрые процедуры

- Запустить игру сейчас: `F:\Games\Larp\series-s.cmd` (или через launch.ps1).
- Перенос сейвов между раннерами: larp docs/setup-and-quickstart.md §4 (копировать saves+storage, не вкладывать лишний уровень, бэкапить профиль).
- Обновление larp: UPDATE-zip поверх старой папки; при FULL-лейбле — ждать пересборку на первом старте.
- Проверить статус nv-profile: `F:\Games\Larp\bin\larp.exe nv-profile`.
