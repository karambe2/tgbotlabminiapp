#!/usr/bin/env python3
"""Самостоятельный Telegram-бот «Значение имени» с SQLite."""
import html
import json
import logging
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv
from telegram import (InlineKeyboardButton, InlineKeyboardMarkup, Update,
                      KeyboardButton, ReplyKeyboardMarkup, WebAppInfo)
from telegram.constants import ParseMode
from telegram.ext import (ApplicationBuilder, CallbackQueryHandler, CommandHandler,
                          ContextTypes, MessageHandler, filters)

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / '.env')
TELEGRAM_TOKEN = os.getenv('TELEGRAM_TOKEN', '').strip()
WEB_APP_URL = os.getenv('WEB_APP_URL', '').strip()
DB = None
WELCOME_IMAGE = BASE_DIR / 'assets' / 'welcome.png'
HISTORY_IMAGE = BASE_DIR / 'assets' / 'history.png'
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
# Не печатаем URL запросов с токеном Telegram в консоль.
logging.getLogger('httpx').setLevel(logging.WARNING)
logging.getLogger('httpcore').setLevel(logging.WARNING)
logger = logging.getLogger(__name__)

# Значения имён и тексты сохранены из предыдущей версии бота.
NAMES_SEED = {'александр': {'display': 'Александр',
               'gender': 'мужское',
               'origin': 'древнегреческое',
               'meaning': '«защитник людей», «оберегающий муж»',
               'description': 'Имя связывают с силой, уверенностью и стремлением защищать тех, кто '
                              'дорог. В исторической традиции оно особенно известно благодаря '
                              'Александру Македонскому и множеству правителей, полководцев и '
                              'деятелей культуры.',
               'short': 'Саша, Сашенька, Шура'},
 'алексей': {'display': 'Алексей',
             'gender': 'мужское',
             'origin': 'древнегреческое',
             'meaning': '«защитник», «оберегающий»',
             'description': 'Имя происходит от греческого слова, связанного с защитой и помощью. В '
                            'русской культуре имя Алексей известно много веков.',
             'short': 'Лёша, Алёша'},
 'андрей': {'display': 'Андрей',
            'gender': 'мужское',
            'origin': 'древнегреческое',
            'meaning': '«мужественный», «храбрый»',
            'description': 'Одно из старых европейских имён, происходящее от греческого слова со '
                           'значением мужества и смелости.',
            'short': 'Андрюша, Андрейка'},
 'артём': {'display': 'Артём',
           'gender': 'мужское',
           'origin': 'древнегреческое',
           'meaning': 'часто трактуется как «здоровый», «невредимый»',
           'description': 'Имя связано с древнегреческой традицией и именем Артемий. Современная '
                          'форма Артём стала самостоятельным и очень распространённым именем.',
           'short': 'Тёма, Артёмка'},
 'даниил': {'display': 'Даниил',
            'gender': 'мужское',
            'origin': 'древнееврейское',
            'meaning': '«Бог — мой судья»',
            'description': 'Библейское имя с очень древней историей. В разных языках встречаются '
                           'формы Даниил, Даниэль и Дэниел.',
            'short': 'Даня, Данила'},
 'дмитрий': {'display': 'Дмитрий',
             'gender': 'мужское',
             'origin': 'древнегреческое',
             'meaning': '«посвящённый Деметре»',
             'description': 'Имя связано с древнегреческой богиней земледелия Деметрой. На Руси '
                            'оно получило широкое распространение после принятия христианства.',
             'short': 'Дима, Митя'},
 'иван': {'display': 'Иван',
          'gender': 'мужское',
          'origin': 'древнееврейское',
          'meaning': '«Бог милостив»',
          'description': 'Одно из самых известных славянских имён, хотя его корни древнееврейские. '
                         'Русская форма Иван родственна именам Иоанн, John, Johann и Jean.',
          'short': 'Ваня, Ванечка'},
 'максим': {'display': 'Максим',
            'gender': 'мужское',
            'origin': 'латинское',
            'meaning': '«величайший», «самый большой»',
            'description': 'Имя происходит от латинского maximus. Оно было известно ещё в Древнем '
                           'Риме и позднее широко распространилось в христианской традиции.',
            'short': 'Макс, Максимка'},
 'михаил': {'display': 'Михаил',
            'gender': 'мужское',
            'origin': 'древнееврейское',
            'meaning': '«кто как Бог?»',
            'description': 'Очень древнее библейское имя. В разных странах ему соответствуют формы '
                           'Michael, Michel, Miguel и Michele.',
            'short': 'Миша, Мишка'},
 'никита': {'display': 'Никита',
            'gender': 'мужское',
            'origin': 'древнегреческое',
            'meaning': '«победитель»',
            'description': 'Имя происходит от греческого слова, связанного с победой. В русской '
                           'традиции Никита — мужское имя, хотя в некоторых странах оно иногда '
                           'встречается и как женское.',
            'short': 'Никитка, Ники'},
 'сергей': {'display': 'Сергей',
            'gender': 'мужское',
            'origin': 'латинское',
            'meaning': 'точное древнее значение спорно; связано с римским родовым именем Sergius',
            'description': 'Имя пришло из римской традиции и распространилось в Восточной Европе '
                           'через христианскую культуру.',
            'short': 'Серёжа, Серый'},
 'анна': {'display': 'Анна',
          'gender': 'женское',
          'origin': 'древнееврейское',
          'meaning': '«благодать», «милость»',
          'description': 'Одно из самых распространённых женских имён в мире. Практически во всех '
                         'европейских языках существуют близкие формы этого имени.',
          'short': 'Аня, Анечка'},
 'алиса': {'display': 'Алиса',
           'gender': 'женское',
           'origin': 'древнегерманское',
           'meaning': 'обычно связывается со значением «благородная»',
           'description': 'Имя стало особенно узнаваемым благодаря европейской литературе, в том '
                          'числе книге «Алиса в Стране чудес».',
           'short': 'Алиска, Аля'},
 'анастасия': {'display': 'Анастасия',
               'gender': 'женское',
               'origin': 'древнегреческое',
               'meaning': '«воскресшая», «возвращённая к жизни»',
               'description': 'Женская форма имени Анастасий. Имя широко распространилось в '
                              'православной и европейской традиции.',
               'short': 'Настя, Настенька'},
 'виктория': {'display': 'Виктория',
              'gender': 'женское',
              'origin': 'латинское',
              'meaning': '«победа»',
              'description': 'Имя напрямую связано с латинским victoria — «победа». В римской '
                             'мифологии Виктория была богиней победы.',
              'short': 'Вика, Викуся'},
 'дарья': {'display': 'Дарья',
           'gender': 'женское',
           'origin': 'древнеперсидское',
           'meaning': 'обычно трактуется как «владеющая благом», «сильная»',
           'description': 'Женская форма имени, родственного древнеперсидскому Дарию. В России имя '
                          'известно много столетий.',
           'short': 'Даша, Дашенька'},
 'екатерина': {'display': 'Екатерина',
               'gender': 'женское',
               'origin': 'древнегреческое',
               'meaning': 'традиционно трактуется как «чистая», «непорочная»',
               'description': 'Имя имеет древнюю историю и множество международных форм: '
                              'Catherine, Katherine, Katarina и другие.',
               'short': 'Катя, Катюша'},
 'елена': {'display': 'Елена',
           'gender': 'женское',
           'origin': 'древнегреческое',
           'meaning': 'часто трактуется как «светлая», «сияющая»',
           'description': 'Одно из древнейших европейских имён, знакомое ещё по античной '
                          'мифологии. Елена Прекрасная — один из самых известных образов '
                          'древнегреческих легенд.',
           'short': 'Лена, Леночка'},
 'мария': {'display': 'Мария',
           'gender': 'женское',
           'origin': 'древнееврейское',
           'meaning': 'существует несколько трактовок; точное исходное значение спорно',
           'description': 'Одно из самых распространённых имён в мировой истории. Оно представлено '
                          'во множестве языков: Maria, Mary, Marie и других.',
           'short': 'Маша, Машенька'},
 'полина': {'display': 'Полина',
            'gender': 'женское',
            'origin': 'греко-латинская традиция',
            'meaning': 'значение связывают с именами Аполлинария или Pauline',
            'description': 'У имени существует несколько версий происхождения. В русском языке '
                           'Полина давно используется как самостоятельное имя.',
            'short': 'Поля, Полинка'},
 'софия': {'display': 'София',
           'gender': 'женское',
           'origin': 'древнегреческое',
           'meaning': '«мудрость»',
           'description': 'Имя происходит от греческого sophia — «мудрость». Распространены формы '
                          'София и Софья.',
           'short': 'Соня, Софа'}}
WELCOME_TEXT = '👋 <b>Привет!</b>\n\nЯ бот о происхождении и значении имён.\n\nЗдесь можно узнать:\n• откуда произошло имя;\n• что оно означает;\n• какие у него есть краткие формы;\n• несколько интересных фактов.\n\nВыбирай действие ниже 👇'
ABOUT_TEXT = '📚 <b>О проекте</b>\n\nИмена путешествуют между языками и культурами сотни и даже тысячи лет. Одно и то же имя может иметь несколько форм и трактовок.\n\nБот показывает распространённые версии происхождения и значения имён. Это справочная информация, а не характеристика личности человека.'
HISTORY_TEXT = '📖 <b>Как появились имена?</b>\n\nПервые личные имена часто описывали человека, его происхождение, семью, профессию, внешность или пожелание родителей.\n\nСо временем имена переходили из языка в язык и меняли звучание. Например, один древний корень мог дать несколько современных форм в разных странах.\n\n🌍 Поэтому у знакомого имени нередко есть десятки «родственников» по всему миру.'

ALIASES = {
    'саша': 'александр', 'шура': 'александр',
    'леша': 'алексей', 'алеша': 'алексей',
    'андрюша': 'андрей', 'тема': 'артём', 'даня': 'даниил',
    'дима': 'дмитрий', 'ваня': 'иван', 'макс': 'максим',
    'миша': 'михаил', 'ник': 'никита', 'сережа': 'сергей',
    'аня': 'анна', 'настя': 'анастасия', 'вика': 'виктория',
    'даша': 'дарья', 'катя': 'екатерина', 'лена': 'елена',
    'маша': 'мария', 'поля': 'полина', 'соня': 'софия',
    'софья': 'софия',
}


def normalize_name(name: str) -> str:
    return name.strip().casefold().replace('ё', 'е')


def resolve_name_key(name: str) -> str:
    candidate = normalize_name(name)
    return normalize_name(ALIASES.get(candidate, candidate))


class NameDatabase:
    """Своя SQLite-БД для каждого бота, без сервера и регистрации."""
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connect(self):
        connection = sqlite3.connect(str(self.path), timeout=10)
        try:
            connection.row_factory = sqlite3.Row
            connection.execute('PRAGMA foreign_keys = ON')
            with connection:
                yield connection
        finally:
            connection.close()

    def initialize(self):
        with self.connect() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS names (
                name_key TEXT PRIMARY KEY,
                display TEXT NOT NULL,
                gender TEXT NOT NULL,
                origin TEXT NOT NULL,
                meaning TEXT NOT NULL,
                description TEXT NOT NULL,
                short TEXT NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS sessions (
                user_id TEXT PRIMARY KEY,
                waiting_for_name INTEGER NOT NULL DEFAULT 0
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS name_views (
                name_key TEXT PRIMARY KEY REFERENCES names(name_key),
                views INTEGER NOT NULL DEFAULT 0
            )""")
            db.executemany(
                """INSERT OR IGNORE INTO names
                (name_key, display, gender, origin, meaning, description, short)
                VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [(normalize_name(k), d['display'], d['gender'], d['origin'],
                  d['meaning'], d['description'], d['short'])
                 for k, d in NAMES_SEED.items()]
            )

    def list_names(self, gender: str):
        with self.connect() as db:
            rows = db.execute(
                'SELECT name_key, display FROM names WHERE gender = ? ORDER BY display',
                (gender,)
            ).fetchall()
        return [dict(r) for r in rows]

    def all_display_names(self):
        with self.connect() as db:
            rows = db.execute('SELECT display FROM names ORDER BY display').fetchall()
        return [r['display'] for r in rows]

    def get_name(self, name: str, *, count: bool = True):
        key = resolve_name_key(name)
        with self.connect() as db:
            row = db.execute('SELECT * FROM names WHERE name_key = ?', (key,)).fetchone()
            if row and count:
                db.execute("""INSERT INTO name_views(name_key, views) VALUES (?, 1)
                    ON CONFLICT(name_key) DO UPDATE SET views = views + 1""", (key,))
        return dict(row) if row else None

    def random_name(self):
        with self.connect() as db:
            row = db.execute('SELECT name_key FROM names ORDER BY RANDOM() LIMIT 1').fetchone()
        return self.get_name(row['name_key']) if row else None

    def is_waiting(self, user_id):
        with self.connect() as db:
            row = db.execute('SELECT waiting_for_name FROM sessions WHERE user_id = ?',
                             (str(user_id),)).fetchone()
        return bool(row and row['waiting_for_name'])

    def set_waiting(self, user_id, waiting: bool):
        with self.connect() as db:
            db.execute("""INSERT INTO sessions(user_id, waiting_for_name) VALUES (?, ?)
                ON CONFLICT(user_id) DO UPDATE SET waiting_for_name = excluded.waiting_for_name""",
                (str(user_id), int(waiting)))


def card_text(data: dict) -> str:
    # Разметка HTML нужна Telegram, во VK она снимается перед отправкой.
    def e(value):
        return html.escape(str(value), quote=False)
    return (
        f"✨ <b>{e(data['display'])}</b>\n\n"
        f"🧬 <b>Происхождение:</b> {e(data['origin'])}\n"
        f"💡 <b>Значение:</b> {e(data['meaning'])}\n"
        f"💬 <b>Краткие формы:</b> {e(data['short'])}\n\n"
        f"📜 {e(data['description'])}\n\n"
        '⚠️ <i>Значение имени — часть истории языка и культуры. '
        'Оно не определяет характер или судьбу человека.</i>'
    )

def main_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton('🔎 Узнать значение имени', callback_data='search_name')],
        [InlineKeyboardButton('👨 Мужские имена', callback_data='male_names'),
         InlineKeyboardButton('👩 Женские имена', callback_data='female_names')],
        [InlineKeyboardButton('🎲 Случайное имя', callback_data='random_name')],
        [InlineKeyboardButton('📖 История имён', callback_data='history')],
        [InlineKeyboardButton('ℹ️ О проекте', callback_data='about')],
    ])


def mini_app_keyboard():
    """Кнопка запуска Mini App. Telegram Web Apps в таком режиме доступны в личном чате."""
    return ReplyKeyboardMarkup(
        [[KeyboardButton(
            text='🌐 Открыть мини-приложение',
            web_app=WebAppInfo(url=WEB_APP_URL),
        )]],
        resize_keyboard=True,
        is_persistent=True,
    )


def back_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton('🔎 Другое имя', callback_data='search_name')],
        [InlineKeyboardButton('🏠 Главное меню', callback_data='home')],
    ])


def names_keyboard(gender):
    names = DB.list_names(gender)
    rows = []
    for i in range(0, len(names), 2):
        rows.append([
            InlineKeyboardButton(n['display'], callback_data='name:' + n['name_key'])
            for n in names[i:i + 2]
        ])
    rows.append([InlineKeyboardButton('🏠 Главное меню', callback_data='home')])
    return InlineKeyboardMarkup(rows)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Показывает исходное меню бота и кнопку запуска Mini App."""
    DB.set_waiting(update.effective_user.id, False)
    message = update.effective_message
    if WELCOME_IMAGE.is_file():
        with WELCOME_IMAGE.open('rb') as photo:
            await message.reply_photo(
                photo=photo, caption=WELCOME_TEXT, parse_mode=ParseMode.HTML,
                reply_markup=main_keyboard())
    else:
        await message.reply_text(
            WELCOME_TEXT, parse_mode=ParseMode.HTML, reply_markup=main_keyboard())

    if getattr(update.effective_chat, 'type', None) == 'private' and WEB_APP_URL.startswith('https://'):
        await message.reply_text(
            'Открой мини-приложение, чтобы выбрать имя и получить готовую карточку прямо в этом чате 👇',
            reply_markup=mini_app_keyboard(),
        )
    elif not WEB_APP_URL.startswith('https://'):
        await message.reply_text(
            'Мини-приложение ещё не подключено. Опубликуй index.html через GitHub Pages и '
            'укажи HTTPS-ссылку в WEB_APP_URL в файле .env.'
        )
    else:
        await message.reply_text(
            'Мини-приложение открывается в личном чате с ботом. Перейди в личную переписку и отправь /start.'
        )


async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user_id = update.effective_user.id
    action = query.data or ''
    if action == 'home':
        DB.set_waiting(user_id, False)
        await query.message.reply_text(
            WELCOME_TEXT, parse_mode=ParseMode.HTML, reply_markup=main_keyboard())
    elif action == 'search_name':
        DB.set_waiting(user_id, True)
        await query.message.reply_text(
            '✍️ Напиши имя одним сообщением.\n\nНапример: <b>Никита</b>, '
            '<b>Анна</b> или <b>Максим</b>.',
            parse_mode=ParseMode.HTML,
            reply_markup=InlineKeyboardMarkup([
                [InlineKeyboardButton('🏠 Главное меню', callback_data='home')]]))
    elif action in ('male_names', 'female_names'):
        DB.set_waiting(user_id, False)
        male = action == 'male_names'
        gender = 'мужское' if male else 'женское'
        await query.message.reply_text(
            ('👨 <b>Мужские имена</b>' if male else '👩 <b>Женские имена</b>')
            + '\nВыбери имя:', parse_mode=ParseMode.HTML,
            reply_markup=names_keyboard(gender))
    elif action == 'random_name':
        DB.set_waiting(user_id, False)
        item = DB.random_name()
        if item:
            await query.message.reply_text(
                card_text(item), parse_mode=ParseMode.HTML, reply_markup=back_keyboard())
    elif action == 'history':
        DB.set_waiting(user_id, False)
        if HISTORY_IMAGE.is_file():
            with HISTORY_IMAGE.open('rb') as photo:
                await query.message.reply_photo(
                    photo=photo, caption=HISTORY_TEXT, parse_mode=ParseMode.HTML,
                    reply_markup=back_keyboard())
        else:
            await query.message.reply_text(
                HISTORY_TEXT, parse_mode=ParseMode.HTML, reply_markup=back_keyboard())
    elif action == 'about':
        DB.set_waiting(user_id, False)
        await query.message.reply_text(
            ABOUT_TEXT, parse_mode=ParseMode.HTML, reply_markup=back_keyboard())
    elif action.startswith('name:'):
        DB.set_waiting(user_id, False)
        item = DB.get_name(action.split(':', 1)[1])
        await query.message.reply_text(
            card_text(item) if item else '🤔 Не нашёл это имя в базе.',
            parse_mode=ParseMode.HTML, reply_markup=back_keyboard())


async def web_app_data_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Принимает JSON из Telegram Mini App и отправляет результат обратно в чат."""
    message = update.effective_message
    user_id = update.effective_user.id
    try:
        payload = json.loads(message.web_app_data.data)
    except (TypeError, ValueError, AttributeError):
        await message.reply_text('Не удалось прочитать данные мини-приложения. Открой его заново через /start.')
        return

    if not isinstance(payload, dict):
        await message.reply_text('Получены данные неверного формата. Попробуй ещё раз.')
        return

    action = str(payload.get('action', '')).strip()
    if action == 'lookup':
        requested_name = str(payload.get('name', '')).strip()
        if not requested_name or len(requested_name) > 60:
            await message.reply_text('Укажи корректное имя длиной не более 60 символов.')
            return
        item = DB.get_name(requested_name)
        if not item:
            known = ', '.join(DB.all_display_names())
            await message.reply_text(
                '🤔 Такого имени пока нет в справочнике. Сейчас доступны:\n' + known,
            )
            return
        DB.set_waiting(user_id, False)
        await message.reply_text(
            '📩 <b>Карточка имени из мини-приложения</b>\n\n' + card_text(item),
            parse_mode=ParseMode.HTML,
            reply_markup=back_keyboard(),
        )
    elif action == 'random_name':
        DB.set_waiting(user_id, False)
        item = DB.random_name()
        if item:
            await message.reply_text(
                '🎲 <b>Случайное имя из мини-приложения</b>\n\n' + card_text(item),
                parse_mode=ParseMode.HTML,
                reply_markup=back_keyboard(),
            )
    elif action == 'history':
        DB.set_waiting(user_id, False)
        await message.reply_text(HISTORY_TEXT, parse_mode=ParseMode.HTML, reply_markup=back_keyboard())
    elif action == 'about':
        DB.set_waiting(user_id, False)
        await message.reply_text(ABOUT_TEXT, parse_mode=ParseMode.HTML, reply_markup=back_keyboard())
    else:
        await message.reply_text('Неизвестное действие. Открой мини-приложение через /start.')


async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not DB.is_waiting(update.effective_user.id):
        await update.message.reply_text(
            'Нажми кнопку в меню или отправь /start 👇', reply_markup=main_keyboard())
        return
    item = DB.get_name(update.message.text or '')
    if not item:
        known = ', '.join(DB.all_display_names())
        await update.message.reply_text(
            '🤔 Пока не нашёл это имя в своей базе.\n\n'
            f'<b>Сейчас доступны:</b>\n{html.escape(known)}\n\nПопробуй другое имя.',
            parse_mode=ParseMode.HTML, reply_markup=back_keyboard())
        return
    DB.set_waiting(update.effective_user.id, False)
    await update.message.reply_text(
        card_text(item), parse_mode=ParseMode.HTML, reply_markup=back_keyboard())


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        'Используй /start, выбери «Узнать значение имени» и напиши имя.',
        reply_markup=main_keyboard())


def main():
    global DB
    if not TELEGRAM_TOKEN:
        raise RuntimeError('Не указан TELEGRAM_TOKEN в .env или в переменных окружения')
    DB = NameDatabase(BASE_DIR / 'names_telegram.sqlite3')
    DB.initialize()
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler('start', start))
    app.add_handler(CommandHandler('help', help_command))
    app.add_handler(MessageHandler(filters.StatusUpdate.WEB_APP_DATA, web_app_data_handler))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
    logger.info('Telegram бот запущен. SQLite: %s', DB.path)
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
