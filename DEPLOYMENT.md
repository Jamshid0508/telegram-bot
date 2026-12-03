# Vercel'ga joylashtirish

Bu bot Vercel'da Telegram webhook rejimida ishlaydi. Vercel doimiy ishlaydigan
polling jarayonini saqlab turolmaydi.

## Vercel sozlamalari

1. Upstash Redis bazasi yarating va uning REST URL hamda tokenini oling.
2. Vercel loyihasining **Settings > Environment Variables** bo'limiga quyidagilarni
   qo'shing:
   - `BOT_TOKEN`: Telegram bot tokeni.
   - `WEBHOOK_SECRET`: harf, raqam, `_` yoki `-` dan iborat tasodifiy maxfiy kalit.
   - `UPSTASH_REDIS_REST_URL`: Upstash REST URL'i.
   - `UPSTASH_REDIS_REST_TOKEN`: Upstash REST tokeni.
3. O'zgarishlarni GitHub'ga yuboring va Vercel'da qayta deploy qiling.
4. Deploy tugagach, quyidagi so'rovdagi qiymatlarni almashtirib webhook'ni
   ro'yxatdan o'tkazing:

   ```sh
   curl -X POST "https://api.telegram.org/bot<BOT_TOKEN>/setWebhook" \
     -d "url=https://<vercel-domeningiz>/api/webhook" \
     -d "secret_token=<WEBHOOK_SECRET>"
   ```

`/` manzili ishlash holatini tekshiradi. Quiz holati Upstash Redis'da bir soat
saqlanadi va Vercel Function chaqiruvlari orasida yo'qolmaydi.

Polling rejimini kompyuterda ishga tushirish uchun `.env` faylida `BOT_TOKEN`
bo'lishi va `python bot.py` buyrug'i ishlatilishi kerak. Lokal quiz holati
xotirada saqlanadi. Vercel webhook rejimi faol bo'lganda polling rejimini
parallel ishga tushirmang.
