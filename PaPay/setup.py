from setuptools import setup, Extension

setup(
    name="PaPay",              # モジュールの名前
    version="1.0.0",              # モジュールのバージョン
    author="sekiwada",             # モジュールの作者
    url="",                       # モジュールのホームページ
    description="description",    # モジュールの説明(help(hello)で確認可能)
    install_requires=[],          # 依存パッケージ([pip install -e .]実行時に一緒にインストール)
    extras_require={
        "develop" : [],           # 拡張依存パッケージ([pip install -e . develop]実行時に一緒にインストール)
    },
    ext_modules=[                 # パッケージのソースコード
        Extension('PaPay', ['PaPay_module.c','PaPay.cpp','PaLog.cpp','str2.cpp','tinyxml2.cpp','ParseString.cpp'],
        libraries=['ftd2xx']
        )
    ]
)
