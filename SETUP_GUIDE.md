# SehaTahkim — دليل التثبيت المحلي والنشر

## المتطلبات الأساسية

| الأداة | الإصدار | الرابط |
|--------|---------|--------|
| Python | 3.11 أو أعلى | https://python.org |
| PostgreSQL | 14 أو أعلى | https://postgresql.org |
| Git | أي إصدار | https://git-scm.com |

---

## 1. التشغيل المحلي (Local)

### أ. تحضير قاعدة البيانات

افتح psql أو pgAdmin ونفذ:
```sql
CREATE DATABASE sehatakim;
CREATE USER sehatakim_user WITH PASSWORD 'your_strong_password';
GRANT ALL PRIVILEGES ON DATABASE sehatakim TO sehatakim_user;
```

### ب. تهيئة المشروع

```bash
# 1. استخراج الملفات إلى مجلد
cd SehaTahkim

# 2. إنشاء بيئة افتراضية
python -m venv venv
source venv/bin/activate          # Linux / macOS
# أو على Windows:
# venv\Scripts\activate

# 3. تثبيت المتطلبات
pip install -r requirements.txt

# 4. نسخ ملف الإعدادات
cp .env.example .env
```

### ج. تعديل ملف `.env`

افتح `.env` وعدّل:
```
DB_NAME=sehatakim
DB_USER=sehatakim_user
DB_PASSWORD=your_strong_password
DB_HOST=localhost
DB_PORT=5432
SECRET_KEY=ضع-مفتاح-سري-قوي-هنا
```

### د. استيراد البيانات وتشغيل المشروع

```bash
# تطبيق الـ migrations
python manage.py migrate

# استيراد البيانات (المستخدمين + جميع البيانات الحالية)
# الخيار 1: استخدام SQL dump (الأسرع والأكمل)
psql -U sehatakim_user -d sehatakim -f database/sehatakim_full_dump.sql

# الخيار 2: استخدام Django fixture (إذا واجهت مشاكل مع الخيار 1)
python manage.py loaddata database/fixture_all_data.json

# تجميع الملفات الثابتة
python manage.py collectstatic --noinput

# تشغيل الخادم المحلي
python manage.py runserver
```

### الوصول للتطبيق
- URL: http://localhost:8000
- Admin: http://localhost:8000/admin/

### بيانات الاختبار (كلمة المرور للجميع: `TestPass123!`)
| الدور | البريد الإلكتروني |
|-------|------------------|
| System Admin | sysadmin@sehatakim.local |
| Admin | admin@sehatakim.local |
| Arbitrator | arbitrator@sehatakim.local |
| Lawyer | lawyer@sehatakim.local |
| Expert | expert@sehatakim.local |
| Client | client@sehatakim.local |

---

## 2. النشر على دومين مستقل (Production)

### المتطلبات الإضافية
- سيرفر Linux (Ubuntu 22.04 موصى به)
- Nginx
- Certbot (للـ SSL)

### أ. تثبيت على السيرفر

```bash
# تثبيت Python و PostgreSQL
sudo apt update
sudo apt install python3.11 python3.11-venv python3-pip postgresql nginx certbot python3-certbot-nginx -y

# إنشاء قاعدة البيانات
sudo -u postgres psql -c "CREATE DATABASE sehatakim;"
sudo -u postgres psql -c "CREATE USER sehatakim_user WITH PASSWORD 'STRONG_PASSWORD_HERE';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE sehatakim TO sehatakim_user;"

# رفع الملفات للسيرفر (مثال بـ scp)
scp -r SehaTahkim/ user@your-server:/var/www/sehatakim/
cd /var/www/sehatakim/

# تثبيت المتطلبات
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### ب. ملف `.env` للإنتاج

```bash
cat > .env << 'EOF'
SECRET_KEY=مفتاح-سري-قوي-جداً-من-64-حرف-على-الأقل
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
DB_NAME=sehatakim
DB_USER=sehatakim_user
DB_PASSWORD=STRONG_PASSWORD_HERE
DB_HOST=localhost
DB_PORT=5432
CSRF_TRUSTED_ORIGINS=https://yourdomain.com,https://www.yourdomain.com
DEFAULT_FROM_EMAIL=noreply@yourdomain.com
SUPPORT_EMAIL=support@yourdomain.com
EOF
```

### ج. تهيئة التطبيق

```bash
python manage.py migrate
psql -U sehatakim_user -d sehatakim -f database/sehatakim_full_dump.sql
python manage.py collectstatic --noinput
```

### د. إعداد Gunicorn كـ Service

```bash
sudo nano /etc/systemd/system/sehatakim.service
```

محتوى الملف:
```ini
[Unit]
Description=SehaTahkim Django App
After=network.target

[Service]
User=www-data
WorkingDirectory=/var/www/sehatakim
ExecStart=/var/www/sehatakim/venv/bin/gunicorn \
    --workers 3 \
    --bind unix:/run/sehatakim.sock \
    sehatakim.wsgi:application
EnvironmentFile=/var/www/sehatakim/.env
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable sehatakim
sudo systemctl start sehatakim
```

### هـ. إعداد Nginx

```bash
sudo nano /etc/nginx/sites-available/sehatakim
```

محتوى الملف:
```nginx
server {
    listen 80;
    server_name yourdomain.com www.yourdomain.com;

    location /static/ {
        alias /var/www/sehatakim/staticfiles/;
    }

    location /media/ {
        alias /var/www/sehatakim/uploads/;
    }

    location / {
        proxy_pass http://unix:/run/sehatakim.sock;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/sehatakim /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx

# تفعيل SSL
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```

---

## 3. إعداد Google OAuth (اختياري)

1. اذهب إلى https://console.cloud.google.com
2. أنشئ مشروعاً جديداً
3. فعّل **Google+ API**
4. أضف في **Authorized redirect URIs**:
   - `http://localhost:8000/accounts/google/login/callback/` (محلي)
   - `https://yourdomain.com/accounts/google/login/callback/` (إنتاج)
5. انسخ `Client ID` و `Client Secret` في ملف `.env`

---

## 4. تشغيل الاختبارات

```bash
python manage.py test --keepdb
```

---

## محتوى مجلد `database/`

| الملف | الوصف |
|-------|-------|
| `sehatakim_full_dump.sql` | نسخة كاملة من PostgreSQL — يشمل المستخدمين وكلمات المرور وجميع البيانات |
| `fixture_all_data.json` | بديل بصيغة Django — للاستيراد إذا واجهت مشاكل مع SQL |

