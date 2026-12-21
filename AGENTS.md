# AGENTS.md — правила проекта ABadMemUnit

`ABadMemUnit` — форк `shutterbug2000/ABadAvatar` (он же форк `grimdoomer/Xbox360BadUpdate`): non-persistent software-only hypervisor-эксплойт для Xbox 360, дашборд **17559**, доставляемый через avatar item на Memory Unit. Эксплойт живёт только до выключения/перезагрузки консоли. Рабочая схема v1.3-beta синхронизирована с `bibarub/Xbox360BadUpdate` веткой `avatar-v1.3-mine`.

Эти правила обязательны и для людей, и для агентов OpenCode (`.opencode/agents/`).

## Пайплайн

| Стадия | Где | Что делает |
| --- | --- | --- |
| Stage0 | `Stage1/Avatar/Stage0.asm` | Анти-скам текст, stack pivot. Сжат в avatar item, считается статическим. |
| Stage1 | `Stage1/Avatar/`, `Stage1/TonyHawksAmericanWasteland/`, `Stage1/RockBandBlitz/` | Для Avatar — multi-device загрузчик: создаёт symlink `\??\PAYLOAD:`/`\System??\PAYLOAD:`, пробует payload в `\Device\Mass0\BadUpdatePayload` → `\Device\Mu0\BadUpdatePayload` → `\Device\Harddisk0\Partition1\BadUpdatePayload`, затем ROP через `XeKeysReadFile` читает `BadUpdateExploit-Avatar-Data.bin` в `RuntimeDataSegmentAddress` и `BadUpdateExploit-Avatar-2ndStage.bin` в `second_stage_chain_addressA`, после чего stack pivot. Встроенного data-сегмента нет; `Avatar.asm` — только `XPhysicalAlloc`/`XSetThreadProcessor` и адреса. |
| Stage2 | `Stage2/BadUpdateExploit-2ndStage.asm` | Основная ROP-цепочка, cipher-text lookup (v1.3), загрузка bootanim, подготовка и запуск Stage3. Для AVATAR Stage3 читается из `\System??\PAYLOAD:\BadUpdateExploit-Avatar-3rdStage.bin`. |
| Stage3 | `Stage3/BadUpdateExploit/BadUpdateExploit.cpp`, `Stage3/BadUpdateExploit/ExploitData.h`, `Stage3/BadUpdateExploit/Utilities/`, `Stage3/symbol_table.asm`, `Stage3/ObjLink/` | Полезная нагрузка, патч гипервизора. В v1.3 — C++/ObjLink путь; старые ASM/POC-файлы удалены. Таблица символов из `symbol_table.asm` потребляется линкером `ObjLink` (C#/.NET). Prebuilt `Stage3/BadUpdateExploit-3rdStage.bin` (6768 Б) копируется в payload как `BadUpdateExploit-Avatar-3rdStage.bin`. |
| Stage4 | `Stage4/BadUpdateExploit-4thStage.asm`, `Stage4_CleanHvData_Retail_17559.bin` | Восстановление boot-анимации и очистка данных гипервизора. |
| Общее | `Common/` | `Gadgets.asm`, `KernelConfig_*.asm`, `BadUpdateExploit-Data.asm` (обёртка, собирается в `BadUpdateExploit-Data.bin`/`BadUpdateExploit-Avatar-Data.bin`), `BadUpdateExploit_Data.asm`, `BadUpdateExploit_Data_h.asm`, `GetPayloadCipherText*.asm`, `BadUpdateExploit-MemcpyCipherText.asm`, `BadUpdateExploit-BootAnimHelperGadgets.asm`, `KernelExports_Retail_17559.asm`, `Xam_Retail_17559.asm`, `BuildConfig.asm`. |

Правка Stage1/Stage2/Data требует пересборки payload-файлов (`BadUpdatePayload`/`bin`); если меняется avatar item/Stage1 в профиле, нужна пересборка и переподпись профиля (см. инвариант 5). Правка Stage0 — тоже только через переподпись профиля, hex-edit запрещён.

## Сборка

- Официальный путь — Windows: `build_exploit.bat AVATAR|RBB [RETAIL_BUILD|DEBUG_BUILD]` + `Tools/XePatcher/XePatcher.exe` (каталог `Tools/` не в репозитории, скачивается отдельно). Аргумента выбора Memory Unit больше нет: релиз только для Mu0. Цель `AVATAR` использует `GAME_INC_DIR=Stage1\Avatar` и `STAGE3_BASE_ADDR=90110000`; `--defsym GAME_SAVE_EXPLOIT=1` передаётся в Stage0/Stage1 (только для AVATAR), `Common\BadUpdateExploit-Data.asm`, Stage2 и `Stage3\symbol_table.asm`; Stage4 его не получает.
- Stage3 в v1.3 собирается отдельным C++/ObjLink путём (`Stage3/ObjLink`, Visual Studio). Линковка в `.bat` условная: если `XEDK` не задан, нет `Tools\ObjLink\ObjLink.exe` или `Stage3\BadUpdateExploit.obj`, шаг пропускается и берётся готовый `Stage3\BadUpdateExploit-3rdStage.bin`.
- Скрипт собирает Stage0 и Stage1 (только для `AVATAR`), `Common\BadUpdateExploit-Data.bin`, Stage2, `Stage3\symbol_table.asm` и Stage4; копирует результаты в `bin\<CONFIG>\<GAME>`. Для `AVATAR` имена выходных файлов: `BadUpdateExploit-Avatar-Data.bin`, `BadUpdateExploit-Avatar-2ndStage.bin`, `BadUpdateExploit-Avatar-3rdStage.bin`; рядом копируются `BadUpdateExploit-4thStage.bin`, `update_data.bin`, `xke_update.bin`.
- На Linux допускаются только статические проверки. Запуск сборки через `wine` возможен, но требует подтверждения пользователя и оговорки в отчёте; отсутствие сборки фиксируй явно.

## Жёсткие инварианты

Нарушение любого пункта — риск брика, «кирпича» загрузки или невыгружаемого модуля.

1. **Версия ядра — только 17559.** Адреса ядра берутся из `Common/KernelConfig_Retail_17559.asm`. `KernelConfig_Debug.asm` — не для релизной сборки, его адреса (`0x98030000`) не переносить в retail.
2. **Адреса из `Stage1/Avatar/Avatar.asm`:**
   - `RuntimeDataSegmentAddress = 0x43570000`;
   - `second_stage_chain_addressA = 0x43270000`;
   - `RawFileAddress = 0x43AB9AC8`;
   - `XPhysicalAlloc = 0x92811B50`, `XSetThreadProcessor = 0x921985A0`.

   Stage1 читает `BadUpdateExploit-Avatar-Data.bin` в `RuntimeDataSegmentAddress` и `BadUpdateExploit-Avatar-2ndStage.bin` в `second_stage_chain_addressA`; порядок поиска payload — `\Device\Mass0\BadUpdatePayload` → `\Device\Mu0\BadUpdatePayload` → `\Device\Harddisk0\Partition1\BadUpdatePayload`. Эти адреса и порядок чтения не менять без сверки с `BadUpdateExploit.asm`.
3. **Stage3 грузится на `0x90110000`** (это `BootAnimCodePageAddress` для 17559), а не на `0x98030000`.
4. **Паддинг Stage3 — историческое требование старого ASM-Stage3:** до `0x10000` байт `4E 80 00 20` (без паддинга модуль не выгружался). В v1.3 prebuilt `BadUpdateExploit-3rdStage.bin` — 6768 Б и до `0x10000` не паддится.
5. **Профиль — подписанный CON/STFS.** Профиль `Content/E0002FF78DFBDE7B/FFFE07D1/00010000/E0002FF78DFBDE7B` — CON/STFS пакет с SHA-1 таблицами блоков и RSA-1024 подписью. **Нельзя hex-edit-ить Stage1/avatar item в профиль без пересчёта STFS-хешей (блоки и таблицы) и переподписи ключом консоли (`XeKeysConsolePrivateKeySign`)** — иначе пакет невалиден, консоль не отдаёт avatar item, эксплойт не запускается (в первом релизе v1.3 хеш блока `0x2c000` не совпал с таблицей). Использовать подписанный beta-профиль: sha256 `4cb76f51c179993e382f5055fc4f72a027e1e75cd20ef03e929716cca5c1cfa0` (из `ABadAvatar_v1.3-beta.zip`, 335872 Б). Релиз собран только под Mu0 — левый/первый слот; Mu1 в релиз не входит, потому что подписанного Mu1-профиля для v1.3 никто не публикует (в оригинальном `GamzMaka12/ABadMemUnit` профилей и скриптов подписи нет; старый `aBadMu1.zip` содержит профиль ABadAvatar 1.0, несовместимый с v1.3-beta; beta-профиль `bibarub/ABadAvatar_v1.3-beta` содержит только путь `Mu0`, Stage1 ищет Mass0 → Mu0 → Hdd). Mu0 и Mu1 — альтернативные пакеты, не используются вместе и не являются fallback друг для друга. Если Mu1 нужен, профиль изготавливается самостоятельно: взять shipped подписанный v1.3-профиль; заменить `\Device\Mu0\BadUpdatePayload` → `\Device\Mu1\BadUpdatePayload` (байт `0x30`→`0x31` по смещению `0x2e2fe`, длина та же, меняется блок `0x2e000`); пересчитать SHA-1 блока `0x2e000`, его запись в таблице хешей, затронутые таблицы/top hash и header hash (SHA-1 области `0x344..0xA000`); переподписать CON-заголовок `0x22C..0x344` (PKCS#1 v1.5 SHA-1) ключом своей консоли (`XeKeysConsolePrivateKeySign` либо PC-инструмент с KV своей консоли) **или общеизвестным публичным ключом сообщества** — явно разрешён публичный ключ Horizon (`con_*` settings): consoleID `0912ba26e3`, сертификат консоли `X803395-001` (SHA-1 `6228d9d69644490f84a4cb3bf7debf8a3d7343ec`), RSA-1024/PKCS#1 v1.5 SHA-1, опубликован в открытых исходниках `mrtitanic777/LCEStudio`, `Avexiis/OpenRTM`, `landaire/acceleration`; консоль проверяет цепочку сертификата до Microsoft, а не конкретную консоль, поэтому он валиден на всех консолях. Личные KV/ключи других людей без явного разрешения владельца использовать нельзя; проверить хеши и подпись; положить профиль на Mu1-носитель с теми же 9 файлами `BadUpdatePayload` (пакет и payload идентичны, различается только порт-путь). После запуска не перемещать и не удалять профиль и `BadUpdatePayload`.
6. **Big-endian PowerPC.** Следи за порядком байт в `.long`, `.byte`, hex-таблицах и cipher-text данных; COFF/ObjLink и XEX тоже big-endian.
7. **Boot-animation recovery не ломать.** Stage4 и CleanHvData-бинарь восстанавливают `bootanim.xex`; изменения Stage2/Stage3 не должны оставлять консоль без анимации.
8. **ROP-смещения.** Любая вставка/удаление gadget-а в цепочке сдвигает относительные вычисления (`_second_stage_chain_start`, `+8` для stack pivot). Пересчитывай все зависимые метки и проверяй размеры.
9. **Порядок `EXPLOIT_DATA`.** Символы объявляются в `BadUpdateExploit_Data_h.asm` и определяются в `BadUpdateExploit_Data.asm`; рассинхрон ломает data-сегмент.

## Безопасность и этика

- Эксплойт **непостоянный** и предназначен только для собственной консоли и только оффлайн.
- **НИКОГДА не подключать консоль к Xbox LIVE** и не логиниться в профиль эксплойта. Перед запуском отключай Ethernet и Wi-Fi, выключай auto sign-in (нужен экран выбора профиля), ставь Memory Unit в левый/первый слот (Mu0) и не перемещай/не удаляй профиль и `BadUpdatePayload` после запуска.
- Изменения Stage2/Stage3 и адресов опасны: только по явному плану с подтверждением пользователя и понятным откатом (git-состояние + пересборка payload/профиля).
- Реальную консоль агенты не трогают: никаких XBDM/FTP-подключений, отправки файлов и «прошивок». Полётная проверка — ручной шаг пользователя.
- Не добавлять код, который делает эксплойт постоянным, обходит проверки LIVE или работает с чужими консолями.

## Проверки

Всё, что можно, проверяется на Linux без консоли:

- `python3 validate_final.py` — если такой валидатор есть в дереве; запускать без обхода. Базовый результат v1.3-beta: `65 PASS, 3 WARN, 0 ERROR`.
- Статические проверки ASM:
  - баланс `.if/.endif` и `.macro/.endm`;
  - разрешимость всех `include`-таргетов (`BuildConfig.asm`, `Gadgets.asm`, конфиги игр);
  - консистентность символов `EXPLOIT_DATA` между `_h.asm` и `.asm`;
  - отсутствие конфликт-маркеров `<<<<<<<`, `=======`, `>>>>>>>`.
- Сверка адресов и путей: `0x90110000`, `0x43570000`, `0x43270000`, `0x43AB9AC8`, 17559; symlink `\??\PAYLOAD:`/`\System??\PAYLOAD:` и порядок `Mass0` → `Mu0` → `Harddisk0`.
- Сверка хешей профиля и payload: профиль `sha256 4cb76f51c179993e382f5055fc4f72a027e1e75cd20ef03e929716cca5c1cfa0`; в `BadUpdatePayload` ровно 9 файлов, ключевые хеши — `BadUpdateExploit-Avatar-Data.bin` `7b9834fa…2bcd` (884 Б), `BadUpdateExploit-Avatar-2ndStage.bin` `56e3b4d7…a0798a` (362576 Б), `BadUpdateExploit-Avatar-3rdStage.bin` `b75bed8e…f2ef6fd` (6768 Б), `BadUpdateExploit-4thStage.bin` `25a75b53…13d3cc9` (65920 Б), `default.xex` `73a56435…dc9650` (3917824 Б), `BadStorage.xex.dll` `a94eb5a7…e2dbfde2` (28672 Б); `unzip -t` архива, один корневой каталог, отсутствие старых имён/папок.
- `sha256sum`, `xxd`/`od` для проверки паддинга и порядка байт, `git diff`.
- Полная сборка — только Windows (`build_exploit.bat` + XePatcher). На Linux её отсутствие фиксируется в отчёте.
- Полётная проверка (RoL-паттерны, запуск payload-а) — вручную на консоли, пользователем. У beta-схемы на Mu0 заявлено ~95% успеха за ~2 сек; один неудачный запуск не доказывает регрессию.

## Git

- Работа — в ветках `task/<slug>`, варианты — `alt/*`. Ветки не удалять.
- `git push`, слияние, rebase, перезапись истории и `git reset --hard` запрещены.
- `.git/` не редактировать. Коммиты делает ведущий агент, только файлы задачи.
- Формат сообщения: `тип(область): описание на русском` (как в истории репозитория).

## Агенты и память проекта

- `.opencode/agents/`: `orchestrator` (ведущий), `researcher`, `architect`, `implementer`, `implementer-deep`, `reviewer`, `debugger`, `judge`.
- Заметки, планы и диагнозы — в `research/agents/` (`plan-*.md`, `diagnosis-*.md`, `ГГГГ-ММ-ДД-*.md`).
- Память проекта — MCP `arch-graph` (файл `.opencode/arch-memory.json`). Записывай найденные причины, ограничения и изменения адресов/гаджетов.
- Дорогие модели (`architect`, `implementer-deep`, `judge` — GLM-5.3) — только для действительно сложных задач.

## Стиль правок

- Точечные изменения, без переписывания файлов и рефакторинга соседнего кода.
- Никаких заглушек и `TODO`.
- Комментарии и отчёты — по-русски; существующие английские комментарии в ASM не переводить без задачи.
- Не трогать `README.md`, `Common/`, `Stage*/`, `build_exploit.bat` вне задачи плана.
