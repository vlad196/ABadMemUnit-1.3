# AGENTS.md — правила проекта ABadMemUnit

`ABadMemUnit` — форк `shutterbug2000/ABadAvatar` (он же форк `grimdoomer/Xbox360BadUpdate`): non-persistent software-only hypervisor-эксплойт для Xbox 360, дашборд **17559**, доставляемый через avatar item на Memory Unit. Эксплойт живёт только до выключения/перезагрузки консоли.

Эти правила обязательны и для людей, и для агентов OpenCode (`.opencode/agents/`).

## Пайплайн

| Стадия | Где | Что делает |
| --- | --- | --- |
| Stage0 | `Stage1/Avatar/Stage0.asm` | Анти-скам текст, stack pivot. Сжат в avatar item, считается статическим. |
| Stage1 | `Stage1/Avatar/`, `Stage1/TonyHawksAmericanWasteland/`, `Stage1/RockBandBlitz/` | Для Avatar — компактный загрузчик: ROP через `XeKeysReadFile` читает `BadUpdateExploit-Data.bin` в `RuntimeDataSegmentAddress` и `BadUpdateExploit-2ndStage.bin` в `second_stage_chain_addressA`, затем stack pivot. Встроенного data-сегмента нет; `Avatar.asm` — только `XPhysicalAlloc`/`XSetThreadProcessor` и адреса. |
| Stage2 | `Stage2/BadUpdateExploit-2ndStage.asm` | Основная ROP-цепочка, cipher-text lookup (v1.3), загрузка bootanim, подготовка и запуск Stage3. |
| Stage3 | `Stage3/BadUpdateExploit/BadUpdateExploit.cpp`, `Stage3/BadUpdateExploit/ExploitData.h`, `Stage3/BadUpdateExploit/Utilities/`, `Stage3/symbol_table.asm`, `Stage3/ObjLink/` | Полезная нагрузка, патч гипервизора. В v1.3 — C++/ObjLink путь; старые ASM/POC-файлы удалены. Таблица символов из `symbol_table.asm` потребляется линкером `ObjLink` (C#/.NET). |
| Stage4 | `Stage4/BadUpdateExploit-4thStage.asm`, `Stage4_CleanHvData_Retail_17559.bin` | Восстановление boot-анимации и очистка данных гипервизора. |
| Общее | `Common/` | `Gadgets.asm`, `KernelConfig_*.asm`, `BadUpdateExploit-Data.asm` (обёртка, собирается в `BadUpdateExploit-Data.bin`), `BadUpdateExploit_Data.asm`, `BadUpdateExploit_Data_h.asm`, `GetPayloadCipherText*.asm`, `BadUpdateExploit-MemcpyCipherText.asm`, `BadUpdateExploit-BootAnimHelperGadgets.asm`, `KernelExports_Retail_17559.asm`, `Xam_Retail_17559.asm`, `BuildConfig.asm`. |

Правка Stage1/Stage2/Data требует пересборки avatar item и игровых сейвов; правка Stage0 — hex-edit в avatar item (см. `README.md`).

## Сборка

- Официальный путь — Windows: `build_exploit.bat AVATAR|RBB [RETAIL_BUILD|DEBUG_BUILD] [MU1]` + `Tools/XePatcher/XePatcher.exe` (каталог `Tools/` не в репозитории, скачивается отдельно). Цель `AVATAR` использует `GAME_INC_DIR=Stage1\Avatar`, `STAGE3_BASE_ADDR=90110000` и передаёт `--defsym GAME_SAVE_EXPLOIT=1`; `MU1` (3-й аргумент) добавляет `--defsym MU1=1`.
- На Linux допускаются только статические проверки. Запуск сборки через `wine` возможен, но требует подтверждения пользователя и оговорки в отчёте; отсутствие сборки фиксируй явно.
- Скрипт собирает Stage0, Stage1, `Common\BadUpdateExploit-Data.bin`, Stage2, `Stage3\symbol_table.asm` и Stage4, копирует `.bin` в `bin\<CONFIG>\<GAME>` и напоминает, что сейвы надо пересобрать.
- Stage3 в v1.3 собирается отдельным C++/ObjLink путём (`Stage3/ObjLink`, Visual Studio). Линковка в `.bat` условная: если нет `Tools\ObjLink\ObjLink.exe` или `Stage3\BadUpdateExploit.obj`, шаг пропускается и берётся готовый `Stage3\BadUpdateExploit-3rdStage.bin`.

## Жёсткие инварианты

Нарушение любого пункта — риск брика, «кирпича» загрузки или невыгружаемого модуля.

1. **Версия ядра — только 17559.** Адреса ядра берутся из `Common/KernelConfig_Retail_17559.asm`. `KernelConfig_Debug.asm` — не для релизной сборки, его адреса (`0x98030000`) не переносить в retail.
2. **Адреса из `Stage1/Avatar/Avatar.asm`:**
   - `RuntimeDataSegmentAddress = 0x43570000`;
   - `second_stage_chain_addressA = 0x43270000`;
   - `RawFileAddress = 0x43AB9AC8`;
   - `XPhysicalAlloc = 0x92811B50`, `XSetThreadProcessor = 0x921985A0`.

   Stage1 читает `BadUpdateExploit-Data.bin` в `RuntimeDataSegmentAddress` и `BadUpdateExploit-2ndStage.bin` в `second_stage_chain_addressA`; эти адреса и порядок чтения не менять без сверки с `BadUpdateExploit.asm`.
3. **Stage3 грузится на `0x90110000`** (это `BootAnimCodePageAddress` для 17559), а не на `0x98030000`.
4. **Паддинг Stage3 — историческое требование старого ASM-Stage3:** до `0x10000` байт `4E 80 00 20` (без паддинга модуль не выгружался). В v1.3 prebuilt `BadUpdateExploit-3rdStage.bin` — 6768 Б и до `0x10000` не паддится.
   **Слот Stage1 в avatar item:** профиль `Content/E0002FF78DFBDE7B/FFFE07D1/00010000/E0002FF78DFBDE7B`; avatar item начинается на `0x2a000`, Stage1 пишется на `0x2c200` (+`0x2200`), текущий размер 1344 Б, слот до `0x2e77b` (~9595 Б). Stage1 не должен превышать слот.
   **Пути Mu0/Mu1:** для AVATAR по умолчанию `\Device\Mu0\BadUpdatePayloaded\...`, при `--defsym MU1=1` (аргумент `MU1`) — `\Device\Mu1\BadUpdatePayloaded\...`. Для не-AVATAR (RBB/THAW) — старые `Mass0`/`Harddisk0`-пути.
5. **Big-endian PowerPC.** Следи за порядком байт в `.long`, `.byte`, hex-таблицах и cipher-text данных; COFF/ObjLink и XEX тоже big-endian.
6. **Boot-animation recovery не ломать.** Stage4 и CleanHvData-бинарь восстанавливают `bootanim.xex`; изменения Stage2/Stage3 не должны оставлять консоль без анимации.
7. **ROP-смещения.** Любая вставка/удаление gadget-а в цепочке сдвигает относительные вычисления (`_second_stage_chain_start`, `+8` для stack pivot). Пересчитывай все зависимые метки и проверяй размеры.
8. **Порядок `EXPLOIT_DATA`.** Символы объявляются в `BadUpdateExploit_Data_h.asm` и определяются в `BadUpdateExploit_Data.asm`; рассинхрон ломает data-сегмент.

## Безопасность и этика

- Эксплойт **непостоянный** и предназначен только для собственной консоли и только оффлайн.
- **НИКОГДА не подключать консоль к Xbox LIVE** и не логиниться в профиль эксплойта. Перед запуском отключай Ethernet и Wi-Fi.
- Изменения Stage2/Stage3 и адресов опасны: только по явному плану с подтверждением пользователя и понятным откатом (git-состояние + пересборка сейвов).
- Реальную консоль агенты не трогают: никаких XBDM/FTP-подключений, отправки файлов и «прошивок». Полётная проверка — ручной шаг пользователя.
- Не добавлять код, который делает эксплойт постоянным, обходит проверки LIVE или работает с чужими консолями.

## Проверки

Всё, что можно, проверяется на Linux без консоли:

- `python3 validate_final.py` — если такой валидатор есть в дереве; запускать без обхода.
- Статические проверки ASM:
  - баланс `.if/.endif` и `.macro/.endm`;
  - разрешимость всех `include`-таргетов (`BuildConfig.asm`, `Gadgets.asm`, конфиги игр);
  - консистентность символов `EXPLOIT_DATA` между `_h.asm` и `.asm`;
  - отсутствие конфликт-маркеров `<<<<<<<`, `=======`, `>>>>>>>`.
- Сверка адресов: `0x90110000`, `0x43570000`, `0x43270000`, `0x43AB9AC8`, 17559; слот Stage1 в avatar item (`0x2c200`, ≤9595 Б); пути Mu0/Mu1.
- `sha256sum`, `xxd`/`od` для проверки паддинга и порядка байт, `git diff`.
- Полная сборка — только Windows (`build_exploit.bat` + XePatcher). На Linux её отсутствие фиксируется в отчёте.
- Полётная проверка (RoL-паттерны, запуск payload-а) — вручную на консоли, пользователем. Успех эксплойта вероятностный (~30%), один неудачный запуск не доказывает регрессию.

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
