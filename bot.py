
import logging
import secrets
import os
from io import BytesIO

from PIL import Image, ImageOps
from telegram import Update, InputSticker
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# Токен будет храниться отдельно в настройках Render
TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎨 Привет! Я Sticker Studio!\n\n"
        "Отправь мне фотографию, и я превращу её в стикер.\n\n"
        "Команды:\n"
        "/newpack — создать новый набор\n"
        "/start — начать заново"
    )


async def newpack(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.pop("pack_name", None)

    await update.message.reply_text(
        "📦 Хорошо! Отправь фотографию для нового набора."
    )


def make_sticker(photo_bytes):
    image = Image.open(BytesIO(photo_bytes)).convert("RGBA")

    image = ImageOps.contain(image, (512, 512))

    canvas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))

    x = (512 - image.width) // 2
    y = (512 - image.height) // 2

    canvas.alpha_composite(image, (x, y))

    result = BytesIO()
    canvas.save(result, format="WEBP")
    result.seek(0)

    return result


async def photo_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    message = update.message

    await message.reply_text("✨ Делаю стикер...")

    try:
        photo = message.photo[-1]

        telegram_file = await context.bot.get_file(photo.file_id)

        photo_bytes = await telegram_file.download_as_bytearray()

        sticker_file = make_sticker(photo_bytes)
        sticker_file.name = "sticker.webp"

        bot_info = await context.bot.get_me()
        username = bot_info.username.lower()

        pack_name = context.user_data.get("pack_name")

        sticker = InputSticker(
            sticker=sticker_file,
            format="static",
            emoji_list=["😀"]
        )

        if not pack_name:
            pack_name = (
                f"stickers_{secrets.token_hex(4)}_by_{username}"
            )

            await context.bot.create_new_sticker_set(
                user_id=update.effective_user.id,
                name=pack_name,
                title="My Sticker Studio",
                stickers=[sticker]
            )

            context.user_data["pack_name"] = pack_name

        else:
            await context.bot.add_sticker_to_set(
                user_id=update.effective_user.id,
                name=pack_name,
                sticker=sticker
            )

        await message.reply_text(
            "🎉 Твой стикер готов!\n\n"
            "📦 Добавить набор:\n"
            f"https://t.me/addstickers/{pack_name}\n\n"
            "Можешь отправить ещё фотографию!"
        )

    except Exception:
        logging.exception("Ошибка создания стикера")

        await message.reply_text(
            "Не получилось создать стикер 😔\n"
            "Попробуй другую фотографию или команду /newpack."
        )


def main():
    if not TOKEN:
        raise RuntimeError(
            "Не задан BOT_TOKEN в настройках сервера!"
        )

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("newpack", newpack))
    app.add_handler(
        MessageHandler(filters.PHOTO, photo_handler)
    )

    print("Sticker Studio работает!")

    app.run_polling()


if __name__ == "__main__":
    main()
