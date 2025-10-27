"""
智能数据源选择模块
根据不同国家和指数自动选择最可靠的数据源
"""

import logging
import time
from typing import Dict, List, Optional, Tuple, Any
import pandas as pd
from config import INDEX_MAPPING, SYSTEM_CONFIG
from data_fetcher import MarketDataFetcher

logger = logging.getLogger(__name__)

class SmartDataSource:
    """智能数据源管理器"""
    
    def __init__(self):
        self.source_health = {}  # 数据源健康状态
        self.last_health_check = {}  # 上次健康检查时间
        self.health_check_interval = 300  # 健康检查间隔(秒)
        self.fetcher = MarketDataFetcher()  # 数据获取器实例
        
    def _check_source_health(self, source: str, index_name: str, data_type: str = 'realtime') -> bool:
        """检查数据源健康状态"""
        cache_key = f"{source}_{index_name}_{data_type}"
        current_time = time.time()

        # 如果最近检查过且状态良好，直接返回
        if cache_key in self.last_health_check and current_time - self.last_health_check[cache_key] < self.health_check_interval:
            return self.source_health.get(cache_key, False)

        # sina不适合历史数据
        if source == 'sina' and data_type == 'historical':
            self.source_health[cache_key] = False
            self.last_health_check[cache_key] = current_time
            return False

        try:
            if source == 'eastmoney':
                if data_type == 'realtime':
                    result = self.fetcher.get_realtime_data_eastmoney(index_name)
                else:
                    result = self.fetcher.get_historical_data_eastmoney(index_name, days=1)
            elif source == 'sina':
                result = self.fetcher.get_realtime_data_sina(index_name)
            elif source == 'yfinance':
                if data_type == 'realtime':
                    result = self.fetcher.get_realtime_data_yfinance(index_name)
                else:
                    result = self.fetcher.get_historical_data_yfinance(index_name, days=1)
            else:
                result = None

            is_healthy = result is not None and not result.empty if isinstance(result, pd.DataFrame) else result is not None
            self.source_health[cache_key] = is_healthy
            self.last_health_check[cache_key] = current_time
            return is_healthy
        except Exception as e:
            logger.warning(f"数据源 {source} ({data_type}) 健康检查失败: {e}")
            self.source_health[cache_key] = False
            self.last_health_check[cache_key] = current_time
            return False
    
    def get_best_source(self, index_name: str, data_type: str = 'realtime', exclude_sources: List[str] = None) -> Optional[str]:
        """
        获取最佳数据源
        
        Args:
            index_name: 指数名称
            data_type: 数据类型 ('realtime' 或 'historical')
            exclude_sources: 需要排除的数据源列表
            
        Returns:
            最佳数据源名称，如果没有可用源则返回None
        """
        index_config = INDEX_MAPPING.get(index_name, {})
        if not index_config:
            logger.error(f"未找到指数配置: {index_name}")
            return None
        
        preferred_sources = index_config.get('preferred_sources', [])
        region = index_config.get('region', 'CN')
        
        # 根据数据类型和地区调整优先级
        if data_type == 'historical':
            # 历史数据优先使用yfinance（国际数据更全面）和eastmoney（国内数据更准确）
            if region in ['US', 'HK', 'JP']:
                preferred_sources = ['yfinance'] + [s for s in preferred_sources if s != 'yfinance']
            else:
                preferred_sources = ['eastmoney', 'yfinance'] + [s for s in preferred_sources if s not in ['eastmoney', 'yfinance']]
        
        # 过滤掉需要排除的源
        if exclude_sources:
            preferred_sources = [s for s in preferred_sources if s not in exclude_sources]

        # 按优先级检查数据源健康状态
        for source in preferred_sources:
            if source in index_config and self._check_source_health(source, index_name, data_type):
                logger.info(f"为 {index_name} 选择数据源: {source}")
                return source
        
        # 如果所有优先源都不可用，尝试其他可用源
        all_sources = ['eastmoney', 'sina', 'yfinance']
        if exclude_sources:
            all_sources = [s for s in all_sources if s not in exclude_sources]

        for source in all_sources:
            if source in index_config and source not in preferred_sources:
                if self._check_source_health(source, index_name, data_type):
                    logger.warning(f"为 {index_name} 使用备用数据源: {source}")
                    return source
        
        logger.error(f"没有可用的数据源为指数: {index_name}")
        return None
    
    def get_realtime_data_smart(self, index_name: str, exclude_sources: List[str] = None) -> Optional[Dict]:
        """智能获取实时数据"""
        best_source = self.get_best_source(index_name, 'realtime', exclude_sources=exclude_sources)
        if not best_source:
            return None
        
        index_config = INDEX_MAPPING.get(index_name, {})
        symbol = index_config.get(best_source)
        
        # 更新排除列表
        if exclude_sources is None:
            exclude_sources = []
        exclude_sources.append(best_source)

        try:
            if best_source == 'eastmoney':
                return self.fetcher.get_realtime_data_eastmoney(index_name)
            elif best_source == 'sina':
                return self.fetcher.get_realtime_data_sina(index_name)
            elif best_source == 'yfinance':
                return self.fetcher.get_realtime_data_yfinance(index_name)
        except Exception as e:
            logger.error(f"使用 {best_source} 获取 {index_name} 实时数据失败: {e}")
            # 尝试下一个源
            return self.get_realtime_data_smart(index_name, exclude_sources=exclude_sources)
        
        return None
    
    def get_historical_data_smart(self, index_name: str, days: int = 250, exclude_sources: List[str] = None) -> Optional[pd.DataFrame]:
        """智能获取历史数据"""
        best_source = self.get_best_source(index_name, 'historical', exclude_sources=exclude_sources)
        if not best_source:
            return None
        
        index_config = INDEX_MAPPING.get(index_name, {})
        symbol = index_config.get(best_source)
        
        # 更新排除列表
        if exclude_sources is None:
            exclude_sources = []
        exclude_sources.append(best_source)

        try:
            if best_source == 'eastmoney':
                return self.fetcher.get_historical_data_eastmoney(index_name, days)
            elif best_source == 'yfinance':
                return self.fetcher.get_historical_data_yfinance(index_name, days)
            elif best_source == 'sina':
                # sina主要用于实时数据，历史数据使用eastmoney或yfinance
                logger.warning(f"{best_source} 不适合历史数据，为 {index_name} 尝试其他源")
                # 递归尝试下一个最佳源
                return self.get_historical_data_smart(index_name, days, exclude_sources=exclude_sources)
        except Exception as e:
            logger.error(f"使用 {best_source} 获取 {index_name} 历史数据失败: {e}")
            # 尝试下一个源
            return self.get_historical_data_smart(index_name, days, exclude_sources=exclude_sources)
        
        return None
    
    def get_source_status(self) -> Dict[str, Any]:
        """获取所有数据源状态"""
        status = {
            'healthy_sources': [],
            'unhealthy_sources': [],
            'last_check_time': max(self.last_health_check.values()) if self.last_health_check else 0
        }
        
        for cache_key, is_healthy in self.source_health.items():
            source_info = {
                'key': cache_key,
                'healthy': is_healthy,
                'last_check': self.last_health_check.get(cache_key, 0)
            }
            
            if is_healthy:
                status['healthy_sources'].append(source_info)
            else:
                status['unhealthy_sources'].append(source_info)
        
        return status

# 全局智能数据源实例
smart_source = SmartDataSource()