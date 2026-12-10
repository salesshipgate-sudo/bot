from telethon import TelegramClient, events
from telethon.tl.functions.messages import GetCommonChatsRequest
import json
import re
import time
import requests
from telethon.sessions import StringSession

# الأجزاء المنفصلة
token_part1 = "ghp_15Rzkn9"
token_part2 = "VMxoOLteOTLDaah8"
token_part3 = "FVfFDFe4Qcqjd"

# دمج الأجزاء للحصول على التوكن الكامل
GITHUB_TOKEN = token_part1 + token_part2 + token_part3
GIST_ID = "5ef6dced05d689baf328a26ca69bba78"
processed_media_groups = set()

# تحميل البيانات من Gist
def load_data():
    headers = {"Authorization": f"token {GITHUB_TOKEN}"}
    response = requests.get(f"https://api.github.com/gists/{GIST_ID}", headers=headers)
    if response.status_code == 200:
        files = response.json().get('files', {})
        content = files.get('data27.json', {}).get('content', '{}')
        return json.loads(content)
    else:
        return {}

data = load_data()
source_destination_mapping = {
    int(key): [int(channel_id) for channel_id in value]
    for key, value in data.get("source_destination_mapping", {}).items()
}

words_to_remove = data.get("words_to_remove", [])
lines_to_remove_starting_with = data.get("lines_to_remove_starting_with", [])
sentence_replacements = data.get("sentence_replacements", {})
line_replacements = data.get("line_replacements", {})
ignored_words = data.get("ignored_words", [])
ignored_users = [15966619410, 9876543210]
text_to_add = data.get("text_to_add", [])
selected_words = data.get("selected_words", [])

session = data.get("session", [])
print(session)
session_string = session or "1BJWap1sBu5x6qA8INQIhnJ7zsfmoc2KaJ6ryx7EzU5z7IeB21pOjf5lpT-4xsRowocH7eld0HXHrjFnSCXyvSMgW4RKpN-dMYyW_aZRUnJb3CSPLySVeM2iqgeL61ZY79eRQDJGNo8BSnchpkeGf83w4U1GXWHZp95rLPHAUKwC3UJCSMvQv4mTGCjC7uHoV2QWsV_jEAQFEM4OtKIzOqySkVDttvTSDfrxh4ic9-3J_SLQkneaPj4oG1cHJEoKHrWuksNL6Z0C-4TjuBoCOOPRbdK_648rfAut47s6RW0yXTWyt3XIXLCZWPW7EPIjlTKdLGUrkQxaJ4U7l1s8MSQHJ--ZaCoo="

# إعدادات Telethon
api_id = 23068290
api_hash = 'e38697ea4202276cbaa91d20b99af864'
client = TelegramClient(StringSession(session_string), api_id, api_hash)

app1 = client

# دوال معالجة النصوص
def remove_empty_lines(text):
    lines = text.split("\n")
    return "\n".join(line for line in lines if line.strip())

# ==== تعديل مهم: استخدام \b لضمان مطابقة كلمات كاملة فقط ====
# لإزالة الكلمات
word_patterns_to_remove = [re.compile(r'\b' + re.escape(word) + r'\b') for word in words_to_remove]

# للأسطر التي تبدأ بـ
line_patterns_to_remove_starting_with = [re.compile("^" + re.escape(line_start)) for line_start in lines_to_remove_starting_with]

# لاستبدال الجمل والأسطر
sentence_patterns_to_replace = {re.compile(re.escape(old_sentence)): new_sentence for old_sentence, new_sentence in sentence_replacements.items()}
line_patterns_to_replace = {re.compile("^" + re.escape(old_line)): new_line for old_line, new_line in line_replacements.items()}

def remove_lines_starting_with(text, pattern):
    return "\n".join(line for line in text.split("\n") if not pattern.match(line))

def replace_lines_starting_with(text, pattern, replacement):
    return "\n".join(replacement if pattern.match(line) else line for line in text.split("\n"))

async def preprocess_message_with_regex(message_text):
    text = message_text or ""
    for pattern in word_patterns_to_remove:
        text = pattern.sub("", text)
    for pattern in line_patterns_to_remove_starting_with:
        text = remove_lines_starting_with(text, pattern)
    for pattern, replacement in sentence_patterns_to_replace.items():
        text = pattern.sub(replacement, text)
    for pattern, replacement in line_patterns_to_replace.items():
        text = replace_lines_starting_with(text, pattern, replacement)
    text = remove_empty_lines(text.strip())
    return text

# دالة لحساب عدد المجموعات المشتركة
async def get_common_chats_count(sender_id):
    if sender_id is None:
        return 0
    try:
        input_user = await app1.get_input_entity(sender_id)
        result = await app1(GetCommonChatsRequest(user_id=input_user, max_id=0, limit=100))
        return len(result.chats)
    except Exception as e:
        print(f"Error getting common chats for {sender_id}: {e}")
        return 0

@app1.on(events.NewMessage(chats=list(source_destination_mapping.keys())))
async def copy_message(event):
    try:
        if event.sender_id in ignored_users:
            return

        message_text = event.message.message or ""

        # ==== تعديل مهم: تحقق من الكلمات الممنوعة والمطلوبة ككلمات كاملة فقط ====
        # للكلمات الممنوعة (ignored_words)
        if ignored_words and any(re.search(r'\b' + re.escape(word) + r'\b', message_text) for word in ignored_words):
            print(f"Ignoring message with restricted words: {message_text}")
            return

        # للكلمات المطلوبة (selected_words) – يجب أن تحتوي على إحداها ككلمة كاملة
        if selected_words and not any(re.search(r'\b' + re.escape(word) + r'\b', message_text) for word in selected_words):
            return

        source_chat_id = event.chat_id
        dest_channels = source_destination_mapping.get(source_chat_id, [])
        if not dest_channels:
            return

        # ==== معلومات المرسل (مع طباعة الـ debug والتحسين للرابط) ====
        sender_id = event.sender_id

        # طباعة أولية للـ debug
        print(f"\n[DEBUG] معالجة رسالة جديدة - Message ID: {event.message.id}")
        print(f"[DEBUG] Sender ID الأصلي: {sender_id}")

        sender_name = "غير معروف"
        sender_username = None
        common_count = 0

        if event.sender:
            sender = event.sender
            sender_name = sender.first_name + (f" {sender.last_name}" if getattr(sender, 'last_name', None) else "")
            sender_username = getattr(sender, 'username', None)
            common_count = await get_common_chats_count(sender_id) if sender_id else 0
            print(f"[DEBUG] Sender من event.sender → Name: {sender_name}, Username: @{sender_username}")

        else:
            if sender_id:
                try:
                    sender = await app1.get_entity(sender_id)
                    sender_name = sender.first_name + (f" {sender.last_name}" if getattr(sender, 'last_name', None) else "")
                    sender_username = getattr(sender, 'username', None)
                    common_count = await get_common_chats_count(sender_id)
                    print(f"[DEBUG] Sender من get_entity → Name: {sender_name}, Username: @{sender_username}")
                except Exception as e:
                    print(f"[ERROR] فشل جلب بيانات المستخدم {sender_id}: {e}")
                    sender_name = "غير معروف"
                    sender_username = None
                    common_count = 0
            else:
                sender_name = "القناة"  # رسالة من القناة نفسها (لا مستخدم فردي)
                sender_username = None
                common_count = 0
                print(f"[DEBUG] لا يوجد Sender ID → الرسالة من القناة مباشرة")

        common_marker = "🟢" if common_count < 10 else "🔴" if common_count > 0 else ""

        # ==== بناء الرابط مع طباعة السبب ====
        if sender_username:
            user_link = f"<a href='https://t.me/{sender_username}'>{sender_name}</a>"
            print(f"[SUCCESS] تم إضافة رابط عام: https://t.me/{sender_username}")
        elif sender_id:
            user_link = f"<a href='tg://user?id={sender_id}'>{sender_name}</a>"
            print(f"[SUCCESS] تم إضافة رابط داخلي: tg://user?id={sender_id}")
        else:
            user_link = sender_name
            print(f"[WARNING] لا رابط مضاف → لا يوجد Sender ID ولا Username (غالباً رسالة قناة مجهولة المرسل)")

        print(f"[DEBUG] الاسم النهائي المعروض: {sender_name}")
        print(f"[DEBUG] user_link النهائي: {user_link}")
        print(f"[DEBUG] عدد المجموعات المشتركة: {common_count} {common_marker}")

        # ==== معلومات المجموعة المصدر ====
        chat = event.chat or await app1.get_entity(event.chat_id)
        chat_title = getattr(chat, 'title', 'غير معروف') if chat else 'غير معروف'
        chat_username = getattr(chat, 'username', None) if chat else None

        chat_id_clean = str(event.chat_id)[4:] if str(event.chat_id).startswith("-100") else str(abs(event.chat_id))

        if chat_username:
            chat_link = f"https://t.me/{chat_username}"
            link_base = f"https://t.me/{chat_username}"
        else:
            chat_link = f"https://t.me/c/{chat_id_clean}"
            link_base = f"https://t.me/c/{chat_id_clean}"

        chat_link_html = f"<a href='{chat_link}'>{chat_title}</a>"

        # ==== الجزء الإضافي ====
        addition_lines = [
            f"👤 اسم المستخدم: {user_link}",
            f"🆔 المعرف: {sender_id}" if sender_id else "",
            f"👥 المجموعات المشتركة: {common_marker} {common_count}" if common_marker or common_count > 0 else "",
            f"📌 المجموعة: {chat_link_html}",
            f"────────{chat_id_clean}───1"
        ]
        addition = "\n\n" + "\n".join(line for line in addition_lines if line)

        # ==== معالجة الرسائل العادية ومجموعات الوسائط ====
        if event.grouped_id:
            if event.grouped_id in processed_media_groups:
                return
            processed_media_groups.add(event.grouped_id)
            time.sleep(0.05)

            media_group_msgs = await app1.get_messages(event.chat_id,
                ids=[msg.id for msg in await app1.get_messages(event.chat_id, limit=30)
                     if msg.grouped_id == event.grouped_id])

            media_group_msgs = sorted(media_group_msgs, key=lambda m: m.id)
            first_msg = media_group_msgs[0]
            message_link = f"{link_base}/{first_msg.id}"

            media_files = []
            processed_caption = ""
            for msg in media_group_msgs:
                if msg.message:
                    processed_caption = await preprocess_message_with_regex(msg.message)
                if msg.media:
                    media_files.append(msg.media)

            linked_text = f"<a href='{message_link}'>{processed_caption}</a>" if processed_caption else ""
            new_caption = linked_text + addition if linked_text else addition

            for dest_channel_id in dest_channels:
                await app1.send_file(dest_channel_id, media_files, caption=new_caption, parse_mode="html")

        else:
            processed_caption = await preprocess_message_with_regex(event.message.message or "")
            message_link = f"{link_base}/{event.message.id}"

            linked_text = f"<a href='{message_link}'>{processed_caption}</a>" if processed_caption else ""
            new_caption = linked_text + addition if linked_text else addition

            for dest_channel_id in dest_channels:
                if event.message.media:
                    await app1.send_file(dest_channel_id, event.message.media, caption=new_caption, parse_mode="html")
                else:
                    await app1.send_message(dest_channel_id, new_caption, parse_mode="html")

    except Exception as e:
        print(f"General Error: {e}")

# تشغيل البوت
with app1:
    print("bot1 starting")
    
