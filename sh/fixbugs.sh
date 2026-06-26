#!/bin/bash
# 为 templates 目录下所有 HTML 文件添加规范头部注释

cd /home/liebin/dev/git/agiquant/src/admin/templates

for file in *.html; do
    sed -i '1i\
{#\
  SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>\
  SPDX-License-Identifier: AGPL-3.0-or-later\
  File: src/admin/templates/'"$file"'\
#}' "$file"
done