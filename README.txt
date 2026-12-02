BY King Tournament - автоматична збірка для Windows і Mac (GitHub Actions)

ЩО ПОТРІБНО ОДИН РАЗ
1. Зареєструйтесь на https://github.com (безкоштовно).
2. Створіть новий репозиторій: "+" -> New repository. Назва, наприклад, by-king-tournament.
   Бажано Private (приватний) - так код бачите тільки ви.
3. Завантажте в нього ВСІ файли з цієї папки (разом з папкою .github) і свої logo.png та icon.ico:
   Add file -> Upload files -> перетягніть файли.
   Якщо папка .github не перетягується (на Mac вона прихована: Cmd+Shift+. у Finder), то:
   Add file -> Create new file, у полі імені введіть  .github/workflows/build.yml
   і вставте туди вміст файлу build.yml. Потім Commit changes.

ЯК ЗІБРАТИ ПРОГРАМУ
1. Відкрийте вкладку Actions -> зліва "Build BY King Tournament" -> Run workflow -> Run workflow.
2. Через 5-10 хвилин збірка стане зеленою. Відкрийте її: внизу, в розділі Artifacts, будуть
   - BYKingTournament-Windows  (всередині BYKingTournament_Setup.exe - інсталятор для Windows)
   - BYKingTournament-macOS-AppleSilicon  (.dmg для Mac з чипом Apple M1 і новіші)
   - BYKingTournament-macOS-Intel         (.dmg для старіших Mac з Intel)
   Скачайте, розпакуйте zip і надсилайте друзям.

ПОСТІЙНІ ПОСИЛАННЯ ДЛЯ ДРУЗІВ (Releases)
Створіть тег версії: Releases -> Create a new release -> Choose a tag -> введіть v1.0 -> Create new tag -> Publish.
Збірка запуститься сама, і за кілька хвилин на сторінці Releases з'являться Setup.exe і .dmg
з прямим посиланням, яке можна просто кидати друзям.

ПІСЛЯ ЗМІН У КОДІ
Замініть by_king_tournament.py у репозиторії (Edit/Upload) і знову запустіть Run workflow.

MAC: ЯК ВІДКРИТИ
Програма без платного підпису Apple, тому macOS спочатку блокує її:
1. Відкрийте .dmg і перетягніть програму в Applications.
2. Перший раз запустіть правою кнопкою миші -> Open -> Open.
   Якщо пише, що програма пошкоджена: Terminal -> 
   xattr -cr "/Applications/BY King Tournament.app"
Який dmg брати: меню  -> Про цей Mac. Якщо написано "Чип: Apple ..." - AppleSilicon, якщо "Процесор: Intel" - Intel.

WINDOWS
Setup.exe не підписаний, тому SmartScreen може показати попередження:
More info -> Run anyway.

Безкоштовні ліміти GitHub Actions: для приватних репозиторіїв - 2000 хв/міс (Windows рахується х2, Mac х10),
для публічних - без обмежень. Одна повна збірка займає приблизно 15-25 "розрахункових" хвилин у приватному.

ЛОГОТИП І ІКОНКА (два файли, обидва кладіть поруч з by_king_tournament.py)
  icon.ico - ВСІ іконки: сама програма (.exe), інсталятор, ярлики і іконка кожного вікна. Використовується як є.
  logo.png - логотип там, де він показується В ІНТЕРФЕЙСІ: шапка програми та звіти PDF/PNG.
Щоб іконка була чіткою, у icon.ico мають бути кадри 16, 24, 32, 48, 64, 128 і 256 пікселів.
Скрипт prepare_icons.py під час збірки покаже, які кадри є, і попередить, якщо немає 256x256.
Для Mac іконка .icns робиться з найбільшого кадру icon.ico.
