=====================================================================
 MOSAIC EDITOR -- СБОРКА EXE ДЛЯ WINDOWS (этап 2, ТЗ 1.6 / 8.5)
=====================================================================

Что понадобится:
  * Windows 10/11 x64
  * Python 3.11+ (https://www.python.org/downloads/windows/)
    При установке отметьте "Add python.exe to PATH".

Быстрая сборка:
  1. Скопируйте весь репозиторий на Windows-машину
     (например C:\src\Mosaic_editor).
  2. Двойной клик по build\build.bat  (или выполните его в cmd).
  3. Дождитесь сообщения "BUILD OK".

Результат:
  build\_out\MosaicEditor\MosaicEditor.exe       -- портативное приложение
  build\_out\MosaicEditor-portable.zip           -- тот же комплект архивом

В папке сборки находятся: exe, DLL Qt/Python, ресурсы (иконка,
icons/, palettes/ DMC/Anchor/Gamma). Инсталлятор не требуется --
приложение портативное. Библиотека паттернов (patterns/) создаётся
рядом с exe при первом запуске; данные автосохранения пишутся в
%APPDATA%\MosaicEditor\autosave\.

Ручная сборка (если нужно по шагам):
  python -m venv .venv-build
  .venv-build\Scripts\activate
  pip install PyQt6 numpy pillow pyinstaller
  pyinstaller --clean --noconfirm --distpath build\_out ^
      --workpath build\_work build\mosaic_editor.spec

Проверка сборки:
  * Запустите MosaicEditor.exe.
  * File -> New project, порисуйте кистью (B), залейте (G).
  * Settings -> Language -> Русский -- интерфейс переключается на лету.
  * File -> Export image -- создайте PNG.
  * Закройте и откройте снова: Ctrl+O должен открыть сохранённый .mosaic.

Требования ТЗ, проверенные юнит/UI-тестами (tests/, pytest):
  модель данных, Undo/Redo 3000 шагов, заливка, форматы .mosaic,
  автосохранение, палитры DMC/Anchor/Gamma, паттерны, экспорт.
