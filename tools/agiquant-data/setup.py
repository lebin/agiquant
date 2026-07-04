# SPDX-FileCopyrightText: 2026 Zheng Lie Bin <lebin_zheng@foxmail.com>
# SPDX-License-Identifier: AGPL-3.0-or-later

from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="agiquant-data",
    version="1.0.0",
    author="Zheng Lie Bin",
    author_email="lebin_zheng@foxmail.com",
    description="AgiQuant 量化数据统一接口 — K线/行情/分时图查询（独立于 agiquant src）",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/yourusername/agiquant",
    packages=find_packages(),
    classifiers=[
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
        "License :: OSI Approved :: GNU Affero General Public License v3",
        "Operating System :: OS Independent",
        "Topic :: Office/Business :: Financial",
        "Topic :: Scientific/Engineering :: Information Analysis",
    ],
    python_requires=">=3.10",
    install_requires=[
        "pandas>=1.3.0",
        "akshare>=1.10.0",
    ],
    extras_require={
        "futures": ["tqsdk>=3.0.0"],
    },
    project_urls={
        "Bug Reports": "https://github.com/yourusername/agiquant/issues",
        "Source": "https://github.com/yourusername/agiquant",
    },
)
