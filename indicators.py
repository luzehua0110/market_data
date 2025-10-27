import pandas as pd
import numpy as np
from config import INDICATOR_PARAMS
import logging

logger = logging.getLogger(__name__)

class TechnicalIndicators:
    """技术指标计算器"""
    
    @staticmethod
    def calculate_ma(data, periods=None):
        """计算移动平均线"""
        if periods is None:
            periods = INDICATOR_PARAMS['MA']
        
        result = {}
        for period in periods:
            if len(data) >= period:
                result[f'MA{period}'] = data.rolling(window=period).mean()
            else:
                result[f'MA{period}'] = pd.Series([np.nan] * len(data), index=data.index)
        
        return result
    
    @staticmethod
    def calculate_rsi(data, period=None):
        """计算RSI相对强弱指标"""
        if period is None:
            period = INDICATOR_PARAMS['RSI']
        
        if len(data) < period + 1:
            return pd.Series([np.nan] * len(data), index=data.index)
        
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    @staticmethod
    def calculate_macd(data, fast=None, slow=None, signal=None):
        """计算MACD指标"""
        if fast is None or slow is None or signal is None:
            fast, slow, signal = INDICATOR_PARAMS['MACD']
        
        if len(data) < slow:
            return {
                'MACD': pd.Series([np.nan] * len(data), index=data.index),
                'Signal': pd.Series([np.nan] * len(data), index=data.index),
                'Histogram': pd.Series([np.nan] * len(data), index=data.index)
            }
        
        ema_fast = data.ewm(span=fast).mean()
        ema_slow = data.ewm(span=slow).mean()
        
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=signal).mean()
        histogram = macd_line - signal_line
        
        return {
            'MACD': macd_line,
            'Signal': signal_line,
            'Histogram': histogram
        }
    
    @staticmethod
    def calculate_bollinger_bands(data, period=None, std_dev=None):
        """计算布林带"""
        if period is None or std_dev is None:
            period, std_dev = INDICATOR_PARAMS['BOLL']
        
        if len(data) < period:
            return {
                'BB_Upper': pd.Series([np.nan] * len(data), index=data.index),
                'BB_Middle': pd.Series([np.nan] * len(data), index=data.index),
                'BB_Lower': pd.Series([np.nan] * len(data), index=data.index)
            }
        
        middle = data.rolling(window=period).mean()
        std = data.rolling(window=period).std()
        
        upper = middle + (std * std_dev)
        lower = middle - (std * std_dev)
        
        return {
            'BB_Upper': upper,
            'BB_Middle': middle,
            'BB_Lower': lower
        }
    
    @staticmethod
    def calculate_kdj(high, low, close, k_period=None, d_period=None, j_period=None):
        """计算KDJ指标"""
        if k_period is None or d_period is None or j_period is None:
            k_period, d_period, j_period = INDICATOR_PARAMS['KDJ']
        
        if len(close) < k_period:
            return {
                'K': pd.Series([np.nan] * len(close), index=close.index),
                'D': pd.Series([np.nan] * len(close), index=close.index),
                'J': pd.Series([np.nan] * len(close), index=close.index)
            }
        
        # 计算最高价和最低价的滚动窗口
        lowest_low = low.rolling(window=k_period).min()
        highest_high = high.rolling(window=k_period).max()
        
        # 计算RSV
        rsv = (close - lowest_low) / (highest_high - lowest_low) * 100
        
        # 计算K值
        k = rsv.ewm(alpha=1/d_period).mean()
        
        # 计算D值
        d = k.ewm(alpha=1/j_period).mean()
        
        # 计算J值
        j = 3 * k - 2 * d
        
        return {
            'K': k,
            'D': d,
            'J': j
        }
    
    @staticmethod
    def calculate_volume_indicators(volume, periods=None):
        """计算成交量指标"""
        if periods is None:
            periods = INDICATOR_PARAMS['VOLUME_MA']
        
        result = {}
        for period in periods:
            if len(volume) >= period:
                result[f'VOL_MA{period}'] = volume.rolling(window=period).mean()
            else:
                result[f'VOL_MA{period}'] = pd.Series([np.nan] * len(volume), index=volume.index)
        
        # 计算成交量比率
        if len(volume) >= 5:
            vol_ratio = volume / volume.rolling(window=5).mean()
            result['VOL_RATIO'] = vol_ratio
        else:
            result['VOL_RATIO'] = pd.Series([np.nan] * len(volume), index=volume.index)
        
        return result
    
    @staticmethod
    def calculate_price_change_indicators(data):
        """计算价格变化指标"""
        result = {}
        
        # 日涨跌幅
        result['DAILY_CHANGE'] = data.pct_change()
        
        # 累计涨跌幅
        result['CUMULATIVE_RETURN'] = (1 + result['DAILY_CHANGE']).cumprod() - 1
        
        # 波动率（20日）
        if len(data) >= 20:
            result['VOLATILITY_20'] = result['DAILY_CHANGE'].rolling(window=20).std() * np.sqrt(252)
        else:
            result['VOLATILITY_20'] = pd.Series([np.nan] * len(data), index=data.index)
        
        # 最大回撤
        cumulative = (1 + result['DAILY_CHANGE']).cumprod()
        running_max = cumulative.expanding().max()
        drawdown = (cumulative - running_max) / running_max
        result['MAX_DRAWDOWN'] = drawdown
        
        return result
    
    @classmethod
    def calculate_all_indicators(cls, df):
        """计算所有技术指标"""
        if df.empty or len(df) < 2:
            logger.warning("数据不足，无法计算技术指标")
            return df
        
        result_df = df.copy()
        
        try:
            # 移动平均线
            ma_indicators = cls.calculate_ma(df['close'])
            for key, value in ma_indicators.items():
                result_df[key] = value
            
            # RSI
            result_df['RSI'] = cls.calculate_rsi(df['close'])
            
            # MACD
            macd_indicators = cls.calculate_macd(df['close'])
            for key, value in macd_indicators.items():
                result_df[key] = value
            
            # 布林带
            bb_indicators = cls.calculate_bollinger_bands(df['close'])
            for key, value in bb_indicators.items():
                result_df[key] = value
            
            # KDJ
            if all(col in df.columns for col in ['high', 'low', 'close']):
                kdj_indicators = cls.calculate_kdj(df['high'], df['low'], df['close'])
                for key, value in kdj_indicators.items():
                    result_df[key] = value
            
            # 成交量指标
            if 'volume' in df.columns:
                vol_indicators = cls.calculate_volume_indicators(df['volume'])
                for key, value in vol_indicators.items():
                    result_df[key] = value
            
            # 价格变化指标
            price_indicators = cls.calculate_price_change_indicators(df['close'])
            for key, value in price_indicators.items():
                result_df[key] = value
            
            logger.info(f"成功计算技术指标，数据行数: {len(result_df)}")
            
        except Exception as e:
            logger.error(f"计算技术指标时出错: {e}")
        
        return result_df
    
    @staticmethod
    def get_latest_indicators(df):
        """获取最新的指标值"""
        if df.empty:
            return {}
        
        latest = df.iloc[-1]
        indicators = {}
        
        # 基础数据
        indicators['price'] = {
            'current': latest.get('close', 0),
            'open': latest.get('open', 0),
            'high': latest.get('high', 0),
            'low': latest.get('low', 0),
            'volume': latest.get('volume', 0),
            'change_pct': latest.get('DAILY_CHANGE', 0) * 100 if pd.notna(latest.get('DAILY_CHANGE')) else 0
        }
        
        # 移动平均线
        indicators['ma'] = {}
        for period in INDICATOR_PARAMS['MA']:
            ma_key = f'MA{period}'
            if ma_key in latest and pd.notna(latest[ma_key]):
                indicators['ma'][period] = latest[ma_key]
        
        # 技术指标
        indicators['technical'] = {
            'rsi': latest.get('RSI', np.nan),
            'macd': latest.get('MACD', np.nan),
            'macd_signal': latest.get('Signal', np.nan),
            'macd_histogram': latest.get('Histogram', np.nan),
            'bb_upper': latest.get('BB_Upper', np.nan),
            'bb_middle': latest.get('BB_Middle', np.nan),
            'bb_lower': latest.get('BB_Lower', np.nan),
            'k': latest.get('K', np.nan),
            'd': latest.get('D', np.nan),
            'j': latest.get('J', np.nan)
        }
        
        # 成交量指标
        indicators['volume'] = {
            'vol_ma5': latest.get('VOL_MA5', np.nan),
            'vol_ma10': latest.get('VOL_MA10', np.nan),
            'vol_ratio': latest.get('VOL_RATIO', np.nan)
        }
        
        return indicators

# 测试函数
def test_indicators():
    """测试技术指标计算"""
    # 创建测试数据
    dates = pd.date_range('2023-01-01', periods=100, freq='D')
    np.random.seed(42)
    
    # 模拟股价数据
    price = 3000
    prices = [price]
    
    for _ in range(99):
        change = np.random.normal(0, 0.02)  # 2%的日波动率
        price = price * (1 + change)
        prices.append(price)
    
    df = pd.DataFrame({
        'date': dates,
        'open': prices,
        'high': [p * (1 + abs(np.random.normal(0, 0.01))) for p in prices],
        'low': [p * (1 - abs(np.random.normal(0, 0.01))) for p in prices],
        'close': prices,
        'volume': [np.random.randint(1000000, 10000000) for _ in range(100)]
    })
    
    # 计算技术指标
    df_with_indicators = TechnicalIndicators.calculate_all_indicators(df)
    
    print("技术指标计算测试:")
    print(f"数据行数: {len(df_with_indicators)}")
    print(f"列数: {len(df_with_indicators.columns)}")
    print("\n最新指标值:")
    
    latest_indicators = TechnicalIndicators.get_latest_indicators(df_with_indicators)
    for category, values in latest_indicators.items():
        print(f"{category}: {values}")

if __name__ == "__main__":
    test_indicators()