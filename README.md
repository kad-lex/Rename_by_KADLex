# Rename_by_KADLex

[English](#english) | [Русский](#русский)

## Русский

Портативная программа для переименования серий сериалов в формат `SXXEXX_Название`.
Перетащите файлы в окно — программа сама определит сезон и номер серии из имён
файлов, извлечёт названия серий и покажет предпросмотр новых имён.

![Скриншот](docs/screenshot_ru.png)

### Возможности

- **Drag & drop** — перетащите файлы серий прямо в окно, список сортируется по имени.
- **Автоопределение сезона и серии** из имён файлов: `S01E05`, `1x05`, `E05`/`EP05`,
  «серия 5», ведущий номер `05 - название`. Смешанные сезоны в одном списке
  нумеруются каждый в своём сезоне.
- **Ручные поля «Сезон» и «Серия»** — как только вы их правите, автоопределение
  отключается: сезон применяется ко всем файлам, а поле серии задаёт точку отсчёта
  нумерации (например, `3` — счёт начнётся с E03).
- **Умное название серий.** Название первой серии извлекается автоматически;
  любые ваши правки этого поля (удаление мусора спереди/сзади/в середине,
  добавление префикса вроде названия сериала) применяются ко всем остальным
  сериям по тому же образцу.
- **Предпросмотр** новых имён в реальном времени.
- **Безопасное переименование**: двухпроходное (через временные имена),
  с проверкой конфликтов — существующие файлы не будут перезаписаны.
- **Два языка интерфейса** — RU/EN, выбор запоминается.

### Запуск

**Готовая программа (без Python):** скачайте `Rename_by_KADLex_windows.zip`
из раздела Releases, распакуйте и запустите `Rename_by_KADLex.exe`.

**Из исходников (нужен Python 3.10+):**

```
pip install customtkinter tkinterdnd2
python Rename_by_KADLex.py
```

**Сборка exe самостоятельно:** запустите `Build exe.bat`
(требуются `pip install pyinstaller customtkinter tkinterdnd2`).

### Как пользоваться

1. Перетащите файлы серий в окно (или «Добавить файлы…»).
2. Проверьте предпросмотр. При необходимости задайте сезон/стартовую серию вручную.
3. Подправьте «Название первой серии» — правки применятся ко всем сериям.
4. Нажмите «Переименовать».

## English

A portable tool that renames TV show episodes to the `SXXEXX_Title` format.
Drag files into the window — the app detects the season and episode numbers
from file names, extracts episode titles and shows a live preview of new names.

![Screenshot](docs/screenshot_en.png)

### Features

- **Drag & drop** episode files; the list is sorted by name.
- **Automatic season and episode detection** from file names: `S01E05`, `1x05`,
  `E05`/`EP05`, leading number `05 - title`. Mixed seasons in one list are
  numbered within their own seasons.
- **Manual "Season" and "Episode" fields** — editing them switches off auto
  detection: the season is applied to all files, and the episode field sets
  the starting number (e.g. `3` starts numbering at E03).
- **Smart episode titles.** The first episode title is extracted automatically;
  any edits you make to it (removing junk at the edges or in the middle, adding
  a prefix such as the show name) are applied to all other episodes by the
  same pattern.
- **Live preview** of new names.
- **Safe renaming**: two-pass (via temporary names) with conflict checks —
  existing files are never overwritten.
- **Two UI languages** — RU/EN, the choice is remembered.

### Run

**Ready-to-use app (no Python):** download `Rename_by_KADLex_windows.zip`
from Releases, unzip and run `Rename_by_KADLex.exe`.

**From source (Python 3.10+ required):**

```
pip install customtkinter tkinterdnd2
python Rename_by_KADLex.py
```

**Build the exe yourself:** run `Build exe.bat`
(requires `pip install pyinstaller customtkinter tkinterdnd2`).

### Usage

1. Drag episode files into the window (or click "Add files…").
2. Check the preview. Set the season/starting episode manually if needed.
3. Edit the "First episode title" — the edits are applied to all episodes.
4. Click "RENAME".

## Поддержать / Donate

https://www.donationalerts.com/r/kadlex

## Лицензия / License

**GNU General Public License v3.0** — свободная copyleft-лицензия: можно
использовать, изучать, изменять и распространять (в том числе форки), но
производные работы обязаны распространяться с исходным кодом на тех же
условиях GPL v3. Подробности — в файле [LICENSE](LICENSE).

**GNU General Public License v3.0** — a free copyleft license: you may use,
study, modify and distribute the software (including forks), but derivative
works must be distributed with source code under the same GPL v3 terms.
See [LICENSE](LICENSE) for details.
