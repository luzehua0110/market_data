import pandas as pd
import numpy as np
from datetime import datetime
from config import DIAGNOSIS_THRESHOLDS
import logging

logger = logging.getLogger(__name__)

class MarketDiagnosis:
    """市场诊断分析器"""
    
    def __init__(self):
        self.thresholds = DIAGNOSIS_THRESHOLDS
    
    def analyze_trend(self, df):
        """趋势分析"""
        if df.empty or len(df) < 20:
            return {"trend": "数据不足", "strength": 0, "description": "历史数据不足，无法分析趋势"}
        
        latest = df.iloc[-1]
        
        # 基于移动平均线判断趋势
        trend_signals = []
        
        # MA5 vs MA10
        if pd.notna(latest.get('MA5')) and pd.notna(latest.get('MA10')):
            if latest['MA5'] > latest['MA10']:
                trend_signals.append(1)
            else:
                trend_signals.append(-1)
        
        # MA10 vs MA20
        if pd.notna(latest.get('MA10')) and pd.notna(latest.get('MA20')):
            if latest['MA10'] > latest['MA20']:
                trend_signals.append(1)
            else:
                trend_signals.append(-1)
        
        # 价格相对于MA20的位置
        if pd.notna(latest.get('close')) and pd.notna(latest.get('MA20')):
            if latest['close'] > latest['MA20']:
                trend_signals.append(1)
            else:
                trend_signals.append(-1)
        
        # 计算趋势强度
        if trend_signals:
            trend_strength = sum(trend_signals) / len(trend_signals)
        else:
            trend_strength = 0
        
        # 判断趋势方向
        if trend_strength > 0.3:
            trend = "上升趋势"
            strength = abs(trend_strength)
        elif trend_strength < -0.3:
            trend = "下降趋势"
            strength = abs(trend_strength)
        else:
            trend = "震荡整理"
            strength = 0.5
        
        # 生成描述
        if trend == "上升趋势":
            description = f"市场处于上升趋势，多条均线呈多头排列，趋势强度: {strength:.2f}"
        elif trend == "下降趋势":
            description = f"市场处于下降趋势，多条均线呈空头排列，趋势强度: {strength:.2f}"
        else:
            description = f"市场处于震荡整理状态，方向不明确，建议观望"
        
        return {
            "trend": trend,
            "strength": strength,
            "description": description
        }
    
    def analyze_momentum(self, df):
        """动量分析"""
        if df.empty:
            return {"momentum": "数据不足", "signals": [], "description": "数据不足"}
        
        latest = df.iloc[-1]
        signals = []
        
        # RSI分析
        rsi = latest.get('RSI')
        if pd.notna(rsi):
            if rsi < self.thresholds['RSI']['oversold']:
                signals.append({"indicator": "RSI", "signal": "超卖", "value": rsi, "level": "买入信号"})
            elif rsi > self.thresholds['RSI']['overbought']:
                signals.append({"indicator": "RSI", "signal": "超买", "value": rsi, "level": "卖出信号"})
            else:
                signals.append({"indicator": "RSI", "signal": "正常", "value": rsi, "level": "中性"})
        
        # MACD分析
        macd = latest.get('MACD')
        macd_signal = latest.get('Signal')
        macd_hist = latest.get('Histogram')
        
        if all(pd.notna(x) for x in [macd, macd_signal, macd_hist]):
            if macd > macd_signal and macd_hist > 0:
                signals.append({"indicator": "MACD", "signal": "金叉向上", "value": macd_hist, "level": "买入信号"})
            elif macd < macd_signal and macd_hist < 0:
                signals.append({"indicator": "MACD", "signal": "死叉向下", "value": macd_hist, "level": "卖出信号"})
            else:
                signals.append({"indicator": "MACD", "signal": "震荡", "value": macd_hist, "level": "中性"})
        
        # KDJ分析
        k = latest.get('K')
        d = latest.get('D')
        j = latest.get('J')
        
        if all(pd.notna(x) for x in [k, d, j]):
            if k < 20 and d < 20:
                signals.append({"indicator": "KDJ", "signal": "超卖区域", "value": k, "level": "买入信号"})
            elif k > 80 and d > 80:
                signals.append({"indicator": "KDJ", "signal": "超买区域", "value": k, "level": "卖出信号"})
            elif k > d:
                signals.append({"indicator": "KDJ", "signal": "金叉", "value": k, "level": "买入信号"})
            elif k < d:
                signals.append({"indicator": "KDJ", "signal": "死叉", "value": k, "level": "卖出信号"})
        
        # 综合动量评估
        buy_signals = len([s for s in signals if s['level'] == '买入信号'])
        sell_signals = len([s for s in signals if s['level'] == '卖出信号'])
        
        if buy_signals > sell_signals:
            momentum = "积极"
            description = f"技术指标显示积极信号较多，买入信号{buy_signals}个，卖出信号{sell_signals}个"
        elif sell_signals > buy_signals:
            momentum = "消极"
            description = f"技术指标显示消极信号较多，卖出信号{sell_signals}个，买入信号{buy_signals}个"
        else:
            momentum = "中性"
            description = "技术指标信号相互抵消，市场方向不明确"
        
        return {
            "momentum": momentum,
            "signals": signals,
            "description": description
        }
    
    def analyze_volume(self, df):
        """成交量分析"""
        if df.empty or 'volume' not in df.columns:
            return {"volume_trend": "数据不足", "description": "成交量数据不足"}
        
        latest = df.iloc[-1]
        
        # 成交量比率分析
        vol_ratio = latest.get('VOL_RATIO')
        current_volume = latest.get('volume', 0)
        vol_ma5 = latest.get('VOL_MA5')
        
        volume_signals = []
        
        if pd.notna(vol_ratio):
            if vol_ratio > self.thresholds['VOLUME']['abnormal_ratio']:
                volume_signals.append("放量")
                volume_trend = "放量"
            elif vol_ratio < 0.5:
                volume_signals.append("缩量")
                volume_trend = "缩量"
            else:
                volume_signals.append("正常")
                volume_trend = "正常"
        else:
            volume_trend = "数据不足"
        
        # 价量关系分析
        price_change = latest.get('DAILY_CHANGE', 0)
        if pd.notna(price_change) and pd.notna(vol_ratio):
            if price_change > 0 and vol_ratio > 1.5:
                volume_signals.append("价涨量增")
            elif price_change < 0 and vol_ratio > 1.5:
                volume_signals.append("价跌量增")
            elif price_change > 0 and vol_ratio < 0.8:
                volume_signals.append("价涨量缩")
            elif price_change < 0 and vol_ratio < 0.8:
                volume_signals.append("价跌量缩")
        
        description = f"成交量状态: {volume_trend}"
        if volume_signals:
            description += f"，特征: {', '.join(volume_signals)}"
        
        return {
            "volume_trend": volume_trend,
            "volume_ratio": vol_ratio if pd.notna(vol_ratio) else 0,
            "signals": volume_signals,
            "description": description
        }
    
    def analyze_support_resistance(self, df):
        """支撑阻力分析"""
        if df.empty or len(df) < 20:
            return {"support": None, "resistance": None, "description": "数据不足"}
        
        latest = df.iloc[-1]
        current_price = latest.get('close', 0)
        
        # 基于布林带的支撑阻力
        bb_upper = latest.get('BB_Upper')
        bb_lower = latest.get('BB_Lower')
        bb_middle = latest.get('BB_Middle')
        
        support_levels = []
        resistance_levels = []
        
        if pd.notna(bb_lower):
            support_levels.append({"level": bb_lower, "type": "布林带下轨", "strength": "中等"})
        
        if pd.notna(bb_upper):
            resistance_levels.append({"level": bb_upper, "type": "布林带上轨", "strength": "中等"})
        
        # 基于移动平均线的支撑阻力
        for ma_period in [20, 60]:
            ma_key = f'MA{ma_period}'
            ma_value = latest.get(ma_key)
            if pd.notna(ma_value):
                if ma_value < current_price:
                    support_levels.append({"level": ma_value, "type": f"MA{ma_period}", "strength": "强" if ma_period == 20 else "中等"})
                else:
                    resistance_levels.append({"level": ma_value, "type": f"MA{ma_period}", "strength": "强" if ma_period == 20 else "中等"})
        
        # 找出最近的支撑和阻力
        support = None
        resistance = None
        
        if support_levels:
            support = max(support_levels, key=lambda x: x['level'])
        
        if resistance_levels:
            resistance = min(resistance_levels, key=lambda x: x['level'])
        
        description = f"当前价格: {current_price:.2f}"
        if support:
            description += f"，最近支撑: {support['level']:.2f}({support['type']})"
        if resistance:
            description += f"，最近阻力: {resistance['level']:.2f}({resistance['type']})"
        
        return {
            "support": support,
            "resistance": resistance,
            "support_levels": support_levels,
            "resistance_levels": resistance_levels,
            "description": description
        }
    
    def generate_risk_warning(self, df):
        """生成风险预警"""
        if df.empty:
            return {"risk_level": "未知", "warnings": [], "description": "数据不足"}
        
        warnings = []
        risk_score = 0
        
        latest = df.iloc[-1]
        
        # 价格波动风险
        volatility = latest.get('VOLATILITY_20')
        if pd.notna(volatility) and volatility > 0.3:  # 年化波动率超过30%
            warnings.append({"type": "高波动风险", "level": "高", "description": f"20日年化波动率达到{volatility:.1%}"})
            risk_score += 3
        
        # 技术指标极值风险
        rsi = latest.get('RSI')
        if pd.notna(rsi):
            if rsi > 80:
                warnings.append({"type": "超买风险", "level": "中", "description": f"RSI达到{rsi:.1f}，市场可能过热"})
                risk_score += 2
            elif rsi < 20:
                warnings.append({"type": "超卖风险", "level": "中", "description": f"RSI降至{rsi:.1f}，市场可能超跌"})
                risk_score += 2
        
        # 成交量异常风险
        vol_ratio = latest.get('VOL_RATIO')
        if pd.notna(vol_ratio) and vol_ratio > 3:
            warnings.append({"type": "成交量异常", "level": "中", "description": f"成交量放大{vol_ratio:.1f}倍，需关注资金动向"})
            risk_score += 2
        
        # 价格变化风险
        price_change = latest.get('DAILY_CHANGE', 0)
        if pd.notna(price_change):
            if abs(price_change) > 0.05:  # 单日涨跌超过5%
                warnings.append({"type": "价格剧烈波动", "level": "高", "description": f"单日涨跌幅达到{price_change:.1%}"})
                risk_score += 3
        
        # 最大回撤风险
        max_drawdown = latest.get('MAX_DRAWDOWN')
        if pd.notna(max_drawdown) and max_drawdown < -0.2:  # 回撤超过20%
            warnings.append({"type": "大幅回撤", "level": "高", "description": f"最大回撤达到{max_drawdown:.1%}"})
            risk_score += 3
        
        # 确定风险等级
        if risk_score >= 6:
            risk_level = "高风险"
        elif risk_score >= 3:
            risk_level = "中风险"
        elif risk_score >= 1:
            risk_level = "低风险"
        else:
            risk_level = "正常"
        
        description = f"风险评级: {risk_level}，风险评分: {risk_score}"
        if warnings:
            description += f"，发现{len(warnings)}个风险点"
        
        return {
            "risk_level": risk_level,
            "risk_score": risk_score,
            "warnings": warnings,
            "description": description
        }
    
    def comprehensive_diagnosis(self, df, realtime_data=None):
        """综合诊断分析"""
        diagnosis_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        # 各项分析
        trend_analysis = self.analyze_trend(df)
        momentum_analysis = self.analyze_momentum(df)
        volume_analysis = self.analyze_volume(df)
        support_resistance = self.analyze_support_resistance(df)
        risk_warning = self.generate_risk_warning(df)
        
        # 综合评分
        score_factors = []
        
        # 趋势评分
        if trend_analysis['trend'] == '上升趋势':
            score_factors.append(trend_analysis['strength'] * 30)
        elif trend_analysis['trend'] == '下降趋势':
            score_factors.append(-trend_analysis['strength'] * 30)
        else:
            score_factors.append(0)
        
        # 动量评分
        if momentum_analysis['momentum'] == '积极':
            score_factors.append(20)
        elif momentum_analysis['momentum'] == '消极':
            score_factors.append(-20)
        else:
            score_factors.append(0)
        
        # 风险评分
        risk_penalty = {
            '正常': 0,
            '低风险': -5,
            '中风险': -15,
            '高风险': -30
        }
        score_factors.append(risk_penalty.get(risk_warning['risk_level'], -10))
        
        # 计算综合评分 (0-100)
        raw_score = sum(score_factors)
        comprehensive_score = max(0, min(100, 50 + raw_score))
        
        # 生成综合建议
        if comprehensive_score >= 70:
            recommendation = "积极看多"
            action = "可考虑适当增仓"
        elif comprehensive_score >= 50:
            recommendation = "谨慎乐观"
            action = "保持现有仓位"
        elif comprehensive_score >= 30:
            recommendation = "谨慎观望"
            action = "建议减仓观望"
        else:
            recommendation = "风险较高"
            action = "建议规避风险"
        
        return {
            "diagnosis_time": diagnosis_time,
            "comprehensive_score": comprehensive_score,
            "recommendation": recommendation,
            "action": action,
            "trend_analysis": trend_analysis,
            "momentum_analysis": momentum_analysis,
            "volume_analysis": volume_analysis,
            "support_resistance": support_resistance,
            "risk_warning": risk_warning,
            "realtime_data": realtime_data
        }

# 测试函数
def test_diagnosis():
    """测试诊断功能"""
    from indicators import TechnicalIndicators
    
    # 创建测试数据
    dates = pd.date_range('2023-01-01', periods=100, freq='D')
    np.random.seed(42)
    
    price = 3000
    prices = [price]
    
    for _ in range(99):
        change = np.random.normal(0, 0.02)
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
    
    # 进行诊断
    diagnosis = MarketDiagnosis()
    result = diagnosis.comprehensive_diagnosis(df_with_indicators)
    
    print("大盘诊断测试结果:")
    print(f"诊断时间: {result['diagnosis_time']}")
    print(f"综合评分: {result['comprehensive_score']}")
    print(f"投资建议: {result['recommendation']}")
    print(f"操作建议: {result['action']}")
    print(f"趋势分析: {result['trend_analysis']['description']}")
    print(f"动量分析: {result['momentum_analysis']['description']}")
    print(f"成交量分析: {result['volume_analysis']['description']}")
    print(f"风险预警: {result['risk_warning']['description']}")

if __name__ == "__main__":
    test_diagnosis()