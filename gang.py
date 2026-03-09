import asyncio
import aiohttp
from bs4 import BeautifulSoup
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import ReplyKeyboardBuilder

# ВНИМАНИЕ: Используйте НОВЫЙ токен из @BotFather!
API_TOKEN = '7566161226:AAEJ9hQbWRwdrFCRiXPvmjWkSWXqnD2G-CM'

bot = Bot(token=API_TOKEN)
dp = Dispatcher()


# Состояния для опроса пользователя
class SearchStates(StatesGroup):
    choosing_brand = State()
    entering_min_price = State()
    entering_max_price = State()


HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36'
}


async def get_auto_data(brand, p_from, p_to):
    # Формируем URL с параметрами цены
    url = f"https://auto.ru{brand}/all/?price_from={p_from}&price_to={p_to}"

    async with aiohttp.ClientSession(headers=HEADERS) as session:
        try:
            async with session.get(url, timeout=10) as response:
                if response.status != 200: return None
                soup = BeautifulSoup(await response.text(), 'html.parser')
                items = soup.find_all('div', class_='ListingItem', limit=3)

                results = []
                for item in items:
                    title = item.find('a', class_='ListingItemTitle__link').text.strip()
                    price = item.find('div', class_='ListingItemPrice__content').text.strip().replace('\xa0', ' ')
                    link = item.find('a', class_='ListingItemTitle__link')['href']
                    img = item.find('img')
                    img_url = "https:" + img['src'] if img and 'src' in img.attrs else None
                    results.append({"text": f"🚗 {title}\n💰 Цена: {price}\n🔗 [Открыть]({link})", "photo": img_url})
                return results
        except:
            return None


@dp.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext):
    await state.clear()
    builder = ReplyKeyboardBuilder()
    for b in ["BMW", "Mercedes", "Toyota", "LADA"]: builder.button(text=b)
    builder.adjust(2)
    await message.answer("Выберите марку машины:", reply_markup=builder.as_markup(resize_keyboard=True))
    await state.set_state(SearchStates.choosing_brand)


@dp.message(SearchStates.choosing_brand)
async def brand_chosen(message: types.Message, state: FSMContext):
    brand_map = {"BMW": "bmw", "Mercedes": "mercedes", "Toyota": "toyota", "LADA": "vaz"}
    if message.text not in brand_map:
        await message.answer("Пожалуйста, выберите марку из списка на кнопках.")
        return
    await state.update_data(brand=brand_map[message.text])
    await message.answer(f"Выбрано: {message.text}. Введите минимальную цену (только цифры, например 500000):",
                         reply_markup=types.ReplyKeyboardRemove())
    await state.set_state(SearchStates.entering_min_price)


@dp.message(SearchStates.entering_min_price)
async def min_price_step(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Введите цену числом!")
        return
    await state.update_data(min_p=message.text)
    await message.answer("Введите максимальную цену (например 1500000):")
    await state.set_state(SearchStates.entering_max_price)


@dp.message(SearchStates.entering_max_price)
async def max_price_step(message: types.Message, state: FSMContext):
    if not message.text.isdigit():
        await message.answer("Введите цену числом!")
        return

    user_data = await state.get_data()
    brand = user_data['brand']
    min_p = user_data['min_p']
    max_p = message.text

    await message.answer(f"🔍 Ищу машины от {min_p} до {max_p} руб...")

    results = await get_auto_data(brand, min_p, max_p)

    if not results:
        await message.answer("Ничего не нашли или сайт заблокировал запрос. Попробуйте позже.")
    else:
        for car in results:
            if car['photo']:
                await message.answer_photo(photo=car['photo'], caption=car['text'], parse_mode="Markdown")
            else:
                await message.answer(car['text'], parse_mode="Markdown")

    await state.clear()
    await message.answer("Поиск завершен. Введите /start для нового поиска.")


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
