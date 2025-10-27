# 大盘数据展示和诊断系统配置文件

# API配置
API_CONFIG = {
    # 东方财富API (免费)
    'eastmoney': {
        'base_url': 'http://push2.eastmoney.com/api/qt/stock/get',
        'kline_url': 'http://push2his.eastmoney.com/api/qt/stock/kline/get',
        'headers': {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://quote.eastmoney.com/'
        }
    },
    # 新浪财经API (免费)
    'sina': {
        'base_url': 'https://hq.sinajs.cn/list=',
        'headers': {
            'Referer': 'https://finance.sina.com.cn'
        }
    },
    # 腾讯财经API (免费)
    'tencent': {
        'base_url': 'https://qt.gtimg.cn/q=',
        'headers': {
            'Referer': 'https://gu.qq.com'
        }
    }
}

# 指数代码映射
INDEX_MAPPING = {
    '上证指数': {
        'eastmoney': '1.000001',
        'sina': 'sh000001',
        'yfinance': '000001.SS',
        'name': '上证综合指数',
        'region': 'CN',
        'preferred_sources': ['eastmoney', 'sina', 'yfinance']
    },
    '深证成指': {
        'eastmoney': '0.399001',
        'sina': 'sz399001',
        'yfinance': '399001.SZ',
        'name': '深证成份指数',
        'region': 'CN',
        'preferred_sources': ['eastmoney', 'sina', 'yfinance']
    },
    '沪深300': {
        'eastmoney': '1.000300',
        'sina': 'sh000300',
        'yfinance': '000300.SS',
        'name': '沪深300指数',
        'region': 'CN',
        'preferred_sources': ['eastmoney', 'sina', 'yfinance']
    },
    '恒生指数': {
        'eastmoney': '116.HSI',
        'sina': 'int_hsi',
        'yfinance': '^HSI',
        'name': '恒生指数',
        'region': 'HK',
        'preferred_sources': ['yfinance', 'eastmoney', 'sina']
    },
    '纳斯达克指数': {
        'eastmoney': '100.IXIC',
        'sina': 'gb_ixic',
        'yfinance': '^IXIC',
        'name': '纳斯达克综合指数',
        'region': 'US',
        'preferred_sources': ['yfinance', 'eastmoney', 'sina']
    },
    '标普500': {
        'eastmoney': '100.SPX',
        'sina': 'gb_spx',
        'yfinance': '^GSPC',
        'name': '标普500指数',
        'region': 'US',
        'preferred_sources': ['yfinance', 'eastmoney', 'sina']
    },
    '道琼斯指数': {
        'eastmoney': '100.DJIA',
        'sina': 'gb_dji',
        'yfinance': '^DJI',
        'name': '道琼斯工业平均指数',
        'region': 'US',
        'preferred_sources': ['yfinance', 'eastmoney', 'sina']
    },
    '日经225': {
        'eastmoney': '100.N225',
        'sina': 'gb_n225',
        'yfinance': '^N225',
        'name': '日经225指数',
        'region': 'JP',
        'preferred_sources': ['yfinance', 'eastmoney', 'sina']
    }
}

# 技术指标参数
INDICATOR_PARAMS = {
    'MA': [5, 10, 20, 60],  # 移动平均线周期
    'RSI': 14,              # RSI周期
    'MACD': [12, 26, 9],    # MACD参数
    'BOLL': [20, 2],        # 布林带参数
    'KDJ': [9, 3, 3],       # KDJ参数
    'VOLUME_MA': [5, 10]    # 成交量均线
}

# 诊断阈值
DIAGNOSIS_THRESHOLDS = {
    'RSI': {
        'oversold': 30,     # 超卖
        'overbought': 70    # 超买
    },
    'MACD': {
        'signal_threshold': 0.01  # 信号阈值
    },
    'VOLUME': {
        'abnormal_ratio': 2.0  # 异常成交量倍数
    },
    'PRICE_CHANGE': {
        'strong_up': 0.03,    # 强势上涨
        'strong_down': -0.03  # 强势下跌
    }
}

# 系统配置
SYSTEM_CONFIG = {
    'data_update_interval': 60,  # 数据更新间隔(秒)
    'history_days': 250,         # 历史数据天数
    'cache_timeout': 300,        # 缓存超时时间(秒)
    'max_retries': 3,           # 最大重试次数
    'request_timeout': 10       # 请求超时时间(秒)
}

# Web界面配置
WEB_CONFIG = {
    'host': '0.0.0.0',
    'port': 8050,
    'auto_adjust_port': True, # 是否自动调整端口
    'debug': True,
    'title': '大盘数据展示与诊断系统'
}