#!/bin/bash
# File: sh/fix_static_path.sh
# 修复静态文件路径：去掉 agiquant 目录层级

set -e

# cd /dev/git/agiquant

echo "1. 移动自定义静态文件..."

# # 移动文件
# mv src/admin/static/agiquant/css src/admin/static/
# mv src/admin/static/agiquant/js src/admin/static/
# rm -rf src/admin/static/agiquant

echo "2. 更新 settings.py..."

# 替换 STATICFILES_DIRS
sed -i 's|BASE_DIR / "static" / "agiquant"|BASE_DIR / "static"|g' src/admin/config/settings.py

echo "3. 更新模板文件中的静态文件路径..."

# 替换模板中的路径
for file in src/admin/templates/*.html; do
    sed -i 's|{% static "agiquant/css/|{% static "css/|g' "$file"
    sed -i 's|{% static "agiquant/js/|{% static "js/|g' "$file"
done

echo "4. 更新 views.py..."

# 替换 views.py 中的路径
sed -i 's|agiquant/css/custom.css|custom.css|g' src/admin/views.py
sed -i 's|agiquant/js/dashboard.js|dashboard.js|g' src/admin/views.py
sed -i 's|agiquant/js/kline.js|kline.js|g' src/admin/views.py

# echo "5. 重新收集静态文件..."

# cd src/admin
# PYTHONPATH=. python manage.py collectstatic --noinput

echo "✅ 完成"