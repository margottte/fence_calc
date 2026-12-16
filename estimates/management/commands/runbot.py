import logging

from asgiref.sync import sync_to_async
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from telegram import ReplyKeyboardMarkup, ReplyKeyboardRemove
from telegram.ext import Application, CommandHandler, MessageHandler, filters

from estimates.bot import dialog
from estimates.services.estimates import create_estimate
from estimates.services.pdf import render_pdf
from estimates.services.spec import Spec, SpecError

logger = logging.getLogger("estimates.bot")


async def _ask(update, prompt):
    question, options = prompt
    if options:
        rows = [options[i:i + 2] for i in range(0, len(options), 2)]
        markup = ReplyKeyboardMarkup(rows, one_time_keyboard=True, resize_keyboard=True)
    else:
        markup = ReplyKeyboardRemove()
    await update.message.reply_text(question, reply_markup=markup)


async def start(update, context):
    flow = dialog.order()
    context.user_data["flow"] = flow
    await _ask(update, next(flow))


async def cancel(update, context):
    context.user_data.clear()
    await update.message.reply_text("Отменено. /start", reply_markup=ReplyKeyboardRemove())


def _build_document(payload, customer):
    estimate = create_estimate(Spec.from_dict(payload), customer)
    return estimate.pk, render_pdf(estimate)


async def answer(update, context):
    flow = context.user_data.get("flow")
    if flow is None:
        await update.message.reply_text("Нажмите /start, чтобы начать расчёт.")
        return
    try:
        await _ask(update, flow.send(update.message.text))
    except StopIteration as finished:
        context.user_data.clear()
        try:
            pk, pdf = await sync_to_async(_build_document)(
                finished.value, update.effective_user.full_name[:200]
            )
        except SpecError as error:
            await update.message.reply_text(f"{error}. /start")
            return
        await update.message.reply_document(
            pdf, filename=f"estimate-{pk}.pdf", reply_markup=ReplyKeyboardRemove()
        )


async def on_error(update, context):
    logger.error("Ошибка в боте", exc_info=context.error)


class Command(BaseCommand):
    help = "Запускает Telegram-бота (long polling)"

    def handle(self, *args, **options):
        if not settings.TELEGRAM_BOT_TOKEN:
            raise CommandError("Задайте TELEGRAM_BOT_TOKEN в .env")
        app = Application.builder().token(settings.TELEGRAM_BOT_TOKEN).build()
        app.add_handler(CommandHandler("start", start))
        app.add_handler(CommandHandler("cancel", cancel))
        app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, answer))
        app.add_error_handler(on_error)
        app.run_polling()
