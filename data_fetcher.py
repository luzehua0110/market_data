'''
import requests
import pandas as pd
import json
import time
from datetime import datetime, timedelta
from config import API_CONFIG, INDEX_MAPPING, SYSTEM_CONFIG
import logging
import yfinance as yf

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MarketDataFetcher:
    """市场数据获取器"""
    
    def __init__(self):
        self.session = requests.Session()
        self.cache = {}
        self.cache_timeout = SYSTEM_CONFIG['cache_timeout']
    
    def _is_cache_valid(self, cache_key):
        """检查缓存是否有效"""
        if cache_key not in self.cache:
            return False
        
        cache_time = self.cache[cache_key]['timestamp']
        return (time.time() - cache_time) < self.cache_timeout
    
    def _get_from_cache(self, cache_key):
        """从缓存获取数据"""
        if self._is_cache_valid(cache_key):
            return self.cache[cache_key]['data']
        return None
    
    def _set_cache(self, cache_key, data):
        """设置缓存"""
        self.cache[cache_key] = {
            'data': data,
            'timestamp': time.time()
        }
    
    def get_realtime_data_sina(self, index_name='上证指数'):
        """从新浪财经获取实时数据"""
        cache_key = f"sina_realtime_{index_name}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data:
            return cached_data
        
        try:
            index_info = INDEX_MAPPING.get(index_name)
            if not index_info or 'sina' not in index_info:
                logger.error(f"未找到 {index_name} 对应的Sina代码")
                return None
            sina_code = index_info['sina']

            url = f"{API_CONFIG['sina']['base_url']}{sina_code}"
            
            response = self.session.get(
                url, 
                headers=API_CONFIG['sina']['headers'],
                timeout=SYSTEM_CONFIG['request_timeout']
            )
            response.raise_for_status()
            
            # 解析新浪数据格式
            content = response.text.strip()
            if 'var hq_str_' in content:
                data_str = content.split('"')[1]
                data_parts = data_str.split(',')
                
                if len(data_parts) >= 32:
                    try:
                        # 安全地转换数据类型，处理可能的异常值
                        def safe_float(value, default=0.0):
                            try:
                                return float(value) if value and value.strip() else default
                            except (ValueError, AttributeError):
                                return default
                        
                        def safe_int(value, default=0):
                            try:
                                return int(float(value)) if value and value.strip() else default
                            except (ValueError, AttributeError):
                                return default
                        
                        current_price = safe_float(data_parts[3])
                        prev_close = safe_float(data_parts[2])
                        
                        result = {
                            'name': data_parts[0] if data_parts[0] else '未知指数',
                            'current_price': current_price,
                            'prev_close': prev_close,
                            'open_price': safe_float(data_parts[1]),
                            'high_price': safe_float(data_parts[4]),
                            'low_price': safe_float(data_parts[5]),
                            'volume': safe_int(data_parts[8]),
                            'amount': safe_float(data_parts[9]),
                            'change': current_price - prev_close,
                            'change_pct': ((current_price - prev_close) / prev_close * 100) if prev_close != 0 else 0,
                            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                            'source': 'sina'
                        }
                    except Exception as parse_error:
                        logger.error(f"新浪数据解析失败: {parse_error}, 原始数据: {data_parts[:10]}")
                        return None
                    
                    self._set_cache(cache_key, result)
                    return result
            
            logger.warning(f"新浪API返回数据格式异常: {content[:100]}")
            return None
            
        except Exception as e:
            logger.error(f"从新浪获取数据失败: {e}")
            return None
    
    def get_realtime_data_eastmoney(self, index_name='上证指数'):
        """从东方财富获取实时数据"""
        cache_key = f"eastmoney_realtime_{index_name}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data:
            return cached_data
        
        try:
            index_info = INDEX_MAPPING.get(index_name)
            if not index_info or 'eastmoney' not in index_info:
                logger.error(f"未找到 {index_name} 对应的Eastmoney代码")
                return None
            em_code = index_info['eastmoney']

            params = {
                'secid': em_code,
                'fields': 'f43,f44,f45,f46,f47,f48,f49,f50,f51,f52,f57,f58,f169,f170,f46,f44,f51,f52'
            }
            
            response = self.session.get(
                API_CONFIG['eastmoney']['base_url'],
                params=params,
                headers=API_CONFIG['eastmoney']['headers'],
                timeout=SYSTEM_CONFIG['request_timeout']
            )
            response.raise_for_status()
            
            data = response.json()
            if data.get('rc') == 0 and data.get('rt') == 0:
                quote_data = data['data']
                
                result = {
                    'name': index_info['name'],
                    'current_price': quote_data.get('f43', 0) / 100,
                    'prev_close': quote_data.get('f60', 0) / 100,
                    'open_price': quote_data.get('f46', 0) / 100,
                    'high_price': quote_data.get('f44', 0) / 100,
                    'low_price': quote_data.get('f45', 0) / 100,
                    'volume': quote_data.get('f47', 0),
                    'amount': quote_data.get('f48', 0),
                    'change': quote_data.get('f169', 0) / 100,
                    'change_pct': quote_data.get('f170', 0) / 100,
                    'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'source': 'eastmoney'
                }
                
                self._set_cache(cache_key, result)
                return result
            
            logger.warning(f"东方财富API返回错误: {data}")
            return None
            
        except Exception as e:
            logger.error(f"从东方财富获取数据失败: {e}")
            return None
    
    def get_historical_data_eastmoney(self, index_name='上证指数', days=250):
        """从东方财富获取历史K线数据"""
        cache_key = f"eastmoney_history_{index_name}_{days}"
        cached_data = self._get_from_cache(cache_key)
        if cached_data is not None:
            return cached_data

        retries = SYSTEM_CONFIG.get('max_retries', 3)
        for attempt in range(retries):
            try:
                index_info = INDEX_MAPPING.get(index_name)
                if not index_info or 'eastmoney' not in index_info:
                    logger.error(f"未找到 {index_name} 对应的Eastmoney历史数据代码")
                    return pd.DataFrame()
                em_code = index_info['eastmoney']
                
                # 计算开始和结束日期
                end_date = datetime.now()
                start_date = end_date - timedelta(days=days * 2)  # 多取一些数据以防节假日
                
                params = {
                    'secid': em_code,
                    'klt': '101',  # 日K线
                    'fqt': '1',    # 前复权
                    'lmt': str(days + 50),  # 限制条数
                    'beg': start_date.strftime('%Y%m%d'),
                    'end': end_date.strftime('%Y%m%d'),
                    'fields1': 'f1,f2,f3,f4,f5,f6',
                    'fields2': 'f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61'
                }
                
                response = self.session.get(
                    API_CONFIG['eastmoney']['kline_url'],
                    params=params,
                    headers=API_CONFIG['eastmoney']['headers'],
                    timeout=SYSTEM_CONFIG['request_timeout']
                )
                response.raise_for_status()
                
                data = response.json()
                
                if data.get('rc') == 0 and data.get('rt') == 0 and data.get('data'):
                    klines = data['data']['klines']
                    df = pd.DataFrame([k.split(',') for k in klines])
                    
                    # 重命名列
                    df.columns = ['date', 'open', 'close', 'high', 'low', 'volume', 'amount', 'amplitude', 'change_pct', 'change', 'turnover']
                    
                    # 数据清洗和类型转换
                    numeric_cols = ['open', 'close', 'high', 'low', 'volume', 'amount', 'amplitude', 'change_pct', 'change', 'turnover']
                    for col in numeric_cols:
                        df[col] = pd.to_numeric(df[col], errors='coerce')
                    
                    df['date'] = pd.to_datetime(df['date'])
                    df = df.sort_values('date').tail(days)
                    
                    self._set_cache(cache_key, df)
                    return df
                
                logger.warning(f"东方财富历史数据API返回错误: rc={data.get('rc')}, rt={data.get('rt')}")
                return pd.DataFrame()

            except requests.exceptions.RequestException as e:
                logger.error(f"从东方财富获取历史数据失败 (尝试 {attempt + 1}/{retries}): {e}")
                if attempt < retries - 1:
                    time.sleep(2 ** attempt)  # 指数退避
                else:
                    return pd.DataFrame()
            except Exception as e:
                logger.error(f"处理东方财富历史数据时发生未知错误: {e}")
                return pd.DataFrame()
        
        return pd.DataFrame()
    
    def get_realtime_data(self, index_code='上证指数'):
        """获取实时数据（多源容错）"""
        # 优先使用新浪API
        data = self.get_realtime_data_sina(index_code)
        if data:
            return data
        
        # 备用东方财富API
        data = self.get_realtime_data_eastmoney(index_code)
        if data:
            return data
        
        logger.error(f"所有数据源都无法获取{index_code}的实时数据")
        return None
    
    def get_historical_data_yfinance(self, index_code='上证指数', days=250):
        """使用yfinance获取历史数据（备用方案）"""
        try:
            # 上证指数的Yahoo Finance代码
            symbol_map = {
                '上证指数': '000001.SS',
                '深圳成指': '399001.SZ',
                '恒生指数': '^HSI',
                '纳斯达克': '^IXIC',
                '标普500': '^GSPC'
            }
            
            symbol = symbol_map.get(index_code, '000001.SS')
            
            # 获取历史数据
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days*2)  # 多获取一些数据以确保有足够的交易日
            
            ticker = yf.Ticker(symbol)
            hist = ticker.history(start=start_date, end=end_date, timeout=SYSTEM_CONFIG.get('request_timeout', 10))

            if hist.empty:
                logger.warning(f'yfinance 未返回 {index_code} 的历史数据')
                return pd.DataFrame()

            # 数据清洗和格式化
            hist.reset_index(inplace=True)
            
            required_cols = ['Date', 'Open', 'High', 'Low', 'Close', 'Volume']
            if not all(col in hist.columns for col in required_cols):
                logger.error(f"yfinance返回的数据缺少必要列: {hist.columns}")
                return pd.DataFrame()

            df = hist[required_cols].copy()
            df.rename(columns={
                'Date': 'date',
                'Open': 'open',
                'High': 'high',
                'Low': 'low',
                'Close': 'close',
                'Volume': 'volume'
            }, inplace=True)

            # 重新计算 change_pct 和 amount，并安全处理
            df['amount'] = df['volume'] * df['close']
            df['change_pct'] = df['close'].pct_change() * 100
            df.fillna({'change_pct': 0}, inplace=True)  # 解决dropna问题

            df = df.tail(days).reset_index(drop=True)
            print(f"通过yfinance获取到 {len(df)} 条历史数据")
            return df
            
        except Exception as e:
            logger.error(f"yfinance获取历史数据失败: {e}")
            return pd.DataFrame()

    def get_realtime_data_yfinance(self, index_name):
        """使用yfinance获取实时数据 (通过获取最新历史数据模拟)"""
        try:
            data = self.get_historical_data_yfinance(index_name, days=5)
            if data is None or data.empty:
                return None
            
            latest_data = data.iloc[-1]
            prev_close = data.iloc[-2]['close'] if len(data) > 1 else latest_data['open']

            return {
                'name': index_name,
                'current_price': latest_data['close'],
                'prev_close': prev_close,
                'open_price': latest_data['open'],
                'high_price': latest_data['high'],
                'low_price': latest_data['low'],
                'volume': latest_data['volume'],
                'amount': latest_data.get('amount', 0),
                'change': latest_data['close'] - prev_close,
                'change_pct': ((latest_data['close'] - prev_close) / prev_close * 100) if prev_close != 0 else 0,
                'timestamp': latest_data['date'],
                'source': 'yfinance'
            }
        except Exception as e:
            logger.error(f"使用yfinance获取 {index_name} 实时数据失败: {e}")
            return None

    def get_historical_data(self, index_code='上证指数', days=250):
        """获取历史数据（多源容错）"""
        # 优先使用东方财富API
        data = self.get_historical_data_eastmoney(index_code, days)
        if not data.empty:
            return data
        
        # 备用yfinance
        logger.info("东方财富API失败，尝试使用yfinance...")
        data = self.get_historical_data_yfinance(index_code, days)
        if not data.empty:
            return data
        
        logger.error(f"所有数据源都无法获取{index_code}的历史数据")
        return pd.DataFrame()

# 测试函数
def test_data_fetcher():
    """测试数据获取功能"""
    fetcher = MarketDataFetcher()
    
    print("测试实时数据获取...")
    realtime_data = fetcher.get_realtime_data('上证指数')
    if realtime_data:
        print(f"实时数据: {realtime_data}")
    else:
        print("获取实时数据失败")
    
    print("\n测试历史数据获取...")
    historical_data = fetcher.get_historical_data('上证指数', 30)
    if not historical_data.empty:
        print(f"历史数据条数: {len(historical_data)}")
        print(historical_data.head())
    else:
        print("获取历史数据失败")

if __name__ == "__main__":
    test_data_fetcher()
'''