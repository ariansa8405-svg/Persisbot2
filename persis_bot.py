# Persis - یک ربات بازی تلگرام (نسخه ساده، کامل و فارسی)
# فایل: persis_bot.py
# نیازمندی‌ها:
#   pip install pytelegrambotapi
# سپس متغیر محیطی BOT_TOKEN را ست کنید یا توکن را در متغیر BOT_TOKEN داخل فایل قرار دهید (توصیه: استفاده از متغیر محیطی)

import os
import sqlite3
import time
import random
import threading
from functools import wraps
from typing import Optional, Dict, Any, List

import telebot
from telebot import types

# ---------- پیکربندی ----------
BOT_TOKEN = os.getenv('BOT_TOKEN') or 'PUT_YOUR_BOT_TOKEN_HERE'
bot = telebot.TeleBot(BOT_TOKEN, parse_mode='HTML')
DB_PATH = 'persis.db'

# ---------- کمک‌ها و متن‌ها به فارسی ----------
WELCOME_TEXT = ('سلام! من پرسیس هستم 🛡️\n'
                'ربات بازیِ کلنی‌ها، اتک‌ها، وارها و مینی‌گیم‌ها — همه به زبان فارسی.\n\n'
                'برای شروع /help رو بزنید.')

HELP_TEXT = (
    'دستورات پایه:\n'
    '/start - ثبت‌نام و خوش‌آمد\n'
    '/profile - مشاهده پروفایل شما\n'
    '/createclan <نام> - ساختن کلن\n'
    '/joinclan <نام یا id> - پیوستن به کلن\n'
    '/leaveclan - خروج از کلن\n'
    '/clans - فهرست کلن‌ها\n'
    '/claninfo <نام یا id> - اطلاعات کلن\n'
    '/shop - فروشگاه\n'
    '/buy <آیتم_id> - خرید از فروشگاه\n'
    '/warrequest - درخواست ورود به صف وار (مچ‌میکینگ)\n'
    '/wars - وارهای اخیر کلن شما\n'
    '/tictactoe - بازی دوز برای کسب پرسیس کوین و تقویت\n'
    '\nراهنما: هر کلن سطحی داره و با بردن وارها لول کلن بالا میره. ارز بازی «پرسیس کوین» نام دارد.')

# ---------- دیتابیس ----------

def init_db():
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()

    # کاربران
    cur.execute('''
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY,
        tg_id INTEGER UNIQUE,
        username TEXT,
        fullname TEXT,
        coins INTEGER DEFAULT 100,
        power INTEGER DEFAULT 1,
        ttt_boost INTEGER DEFAULT 0
    )
    ''')

    # کلن‌ها
    cur.execute('''
    CREATE TABLE IF NOT EXISTS clans (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT UNIQUE,
        owner_tg_id INTEGER,
        level INTEGER DEFAULT 1,
        xp INTEGER DEFAULT 0
    )
    ''')

    # اعضای کلن
    cur.execute('''
    CREATE TABLE IF NOT EXISTS clan_members (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        clan_id INTEGER,
        tg_id INTEGER,
        role TEXT DEFAULT 'member'
    )
    ''')

    # فروشگاه
    cur.execute('''
    CREATE TABLE IF NOT EXISTS shop_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        description TEXT,
        price INTEGER
    )
    ''')

    # آیتم‌های خریداری شده
    cur.execute('''
    CREATE TABLE IF NOT EXISTS user_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        tg_id INTEGER,
        item_id INTEGER,
        active INTEGER DEFAULT 0
    )
    ''')

    # صف وار
    cur.execute('''
    CREATE TABLE IF NOT EXISTS war_queue (
        clan_id INTEGER PRIMARY KEY,
        requested_at INTEGER
    )
    ''')

    # وارها
    cur.execute('''
    CREATE TABLE IF NOT EXISTS wars (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        clan_a INTEGER,
        clan_b INTEGER,
        score_a INTEGER,
        score_b INTEGER,
        winner INTEGER,
        started_at INTEGER
    )
    ''')

    # بازی دوز
    cur.execute('''
    CREATE TABLE IF NOT EXISTS ttt_games (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        player1 INTEGER,
        player2 INTEGER,
        board TEXT,
        turn INTEGER,
        result TEXT DEFAULT 'ongoing'
    )
    ''')

    con.commit()
    con.close()

    # فروشگاه
    con = sqlite3.connect(DB_PATH)
    cur = con.cursor()
    cur.execute('SELECT COUNT(*) FROM shop_items')
    if cur.fetchone()[0] == 0:
        items = [
            ('بوست حمله +20% (یک‌بار)', 'افزایش قدرت حمله برای یک وار', 200),
            ('شیلد دفاع (یک وار)', 'کاهش 15% از امتیاز وار حریف', 180),
            ('حمله اضافه +1', 'یک حمله اضافه در وار بعدی', 250),
            ('بسته پرسیس کوین', '50 پرسیس کوین', 500)
        ]
        cur.executemany('INSERT INTO shop_items (name,description,price) VALUES (?,?,?)', items)
        con.commit()
    con.close()

init_db()

def db_connect():
    return sqlite3.connect(DB_PATH)
