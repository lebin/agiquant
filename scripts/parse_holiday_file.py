#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import json
from collections import defaultdict
from datetime import datetime
import os

def parse_holiday_file(file_path):
    """
    从文件中读取日期，格式为YYYYMMDD
    返回按年份分组的日期列表（不含固定假期）
    """
    holidays = defaultdict(list)
    
    try:
        with open(file_path, 'r') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    # 解析日期
                    date_str = line
                    year = int(date_str[:4])
                    month = int(date_str[4:6])
                    day = int(date_str[6:8])
                    
                    # 验证日期有效性
                    datetime(year, month, day)
                    
                    # 存储为YYYY-MM-DD格式
                    formatted_date = f"{year:04d}-{month:02d}-{day:02d}"
                    holidays[year].append(formatted_date)
                except (ValueError, IndexError) as e:
                    print(f"警告: 跳过无效日期 '{line}': {e}")
                    continue
    except FileNotFoundError:
        print(f"错误: 文件 {file_path} 不存在")
        return {}
    
    return holidays

def add_fixed_holidays(holidays_dict):
    """
    为每年添加固定假期: 1月1日, 5月1日, 10月1日
    """
    result = defaultdict(list)
    
    # 获取所有年份（包括从文件中读取的年份）
    all_years = set(holidays_dict.keys())
    
    # 如果文件为空，至少包含一些常见年份
    if not all_years:
        # 从1991年到2026年
        all_years = set(range(1991, 2027))
    
    for year in all_years:
        # 添加固定假期
        result[year].append(f"{year}-01-01")
        result[year].append(f"{year}-05-01")
        result[year].append(f"{year}-10-01")
        
        # 添加文件中该年份的假期
        if year in holidays_dict:
            result[year].extend(holidays_dict[year])
        
        # 去重并排序
        result[year] = sorted(set(result[year]))
    
    return result

def main():
    # 输入文件路径
    input_file = "/home/liebin/dev/data/holiday_list.txt"
    
    # ===== 方案1：保存到指定目录 =====
    # 直接指定完整路径
    output_file = "/home/liebin/dev/data/holidays.json"
    
    # 或者使用变量拼接
    # output_dir = "/home/liebin/dev/data"
    # output_file = os.path.join(output_dir, "holidays.json")
    
    # 确保输出目录存在
    output_dir = os.path.dirname(output_file)
    if output_dir and not os.path.exists(output_dir):
        print(f"⚠️ 目录不存在，正在创建: {output_dir}")
        os.makedirs(output_dir, exist_ok=True)
    
    # 从文件读取假期
    file_holidays = parse_holiday_file(input_file)
    
    # 添加固定假期
    all_holidays = add_fixed_holidays(file_holidays)
    
    # 按年份排序输出
    sorted_holidays = {str(year): all_holidays[year] for year in sorted(all_holidays.keys())}
    
    # 1. 保存到JSON文件
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(sorted_holidays, f, indent=2, ensure_ascii=False)
    print(f"✅ JSON文件已保存到: {os.path.abspath(output_file)}")
    
    # 2. 同时在控制台打印（前100个字符预览）
    print("\n📋 生成内容预览（前500字符）:")
    json_output = json.dumps(sorted_holidays, indent=2, ensure_ascii=False)
    if len(json_output) > 500:
        print(json_output[:500] + "...\n(完整内容已保存到文件)")
    else:
        print(json_output)

if __name__ == "__main__":
    main()
