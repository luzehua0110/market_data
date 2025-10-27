"""
测试智能数据源选择功能
验证所有指数的数据获取效果
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from smart_data_source import smart_source
from config import INDEX_MAPPING
import time

def test_all_indices():
    """测试所有指数的数据获取"""
    print("开始测试智能数据源选择功能...")
    print("=" * 60)
    
    results = {
        'success': [],
        'failed': [],
        'source_status': {}
    }
    
    for index_name in INDEX_MAPPING.keys():
        print(f"\n测试指数: {index_name}")
        print("-" * 40)
        
        # 测试实时数据获取
        print("测试实时数据获取...")
        realtime_data = None
        start_time = time.time()
        try:
            realtime_data = smart_source.get_realtime_data_smart(index_name)
        except Exception as e:
            print(f"  ERROR: 实时数据获取异常: {e}")
        realtime_time = time.time() - start_time

        if realtime_data:
            print(f"OK: 实时数据获取成功 ({realtime_time:.2f}s)")
            print(f"  数据: {realtime_data}")
        else:
            print(f"FAIL: 实时数据获取失败 ({realtime_time:.2f}s)")

        # 测试历史数据获取
        print("测试历史数据获取...")
        historical_data = None
        start_time = time.time()
        try:
            historical_data = smart_source.get_historical_data_smart(index_name, days=30)
        except Exception as e:
            print(f"  ERROR: 历史数据获取异常: {e}")
        historical_time = time.time() - start_time

        if historical_data is not None and not historical_data.empty:
            print(f"OK: 历史数据获取成功 ({historical_time:.2f}s)")
            print(f"  数据条数: {len(historical_data)}")
            print(f"  数据列: {list(historical_data.columns)}")
        else:
            print(f"FAIL: 历史数据获取失败 ({historical_time:.2f}s)")
        
        # 记录结果
        if realtime_data and historical_data is not None and not historical_data.empty:
            results['success'].append(index_name)
        else:
            results['failed'].append(index_name)
        
        # 获取最佳数据源信息
        best_realtime_source = smart_source.get_best_source(index_name, 'realtime')
        best_historical_source = smart_source.get_best_source(index_name, 'historical')
        
        print(f"  最佳实时数据源: {best_realtime_source}")
        print(f"  最佳历史数据源: {best_historical_source}")
        
        results['source_status'][index_name] = {
            'realtime_source': best_realtime_source,
            'historical_source': best_historical_source,
            'realtime_success': realtime_data is not None,
            'historical_success': historical_data is not None and not historical_data.empty
        }
    
    # 输出总结
    print("\n" + "=" * 60)
    print("测试总结")
    print("=" * 60)
    
    print(f"成功的指数 ({len(results['success'])}): {', '.join(results['success'])}")
    print(f"失败的指数 ({len(results['failed'])}): {', '.join(results['failed'])}")
    
    # 数据源健康状态
    print("\n数据源健康状态:")
    source_status = smart_source.get_source_status()
    print(f"健康的数据源: {len(source_status['healthy_sources'])}")
    print(f"不健康的数据源: {len(source_status['unhealthy_sources'])}")
    
    for source_info in source_status['healthy_sources']:
        print(f"  OK: {source_info['key']}")
    
    for source_info in source_status['unhealthy_sources']:
        print(f"  FAIL: {source_info['key']}")
    
    # 详细结果
    print("\n详细结果:")
    for index_name, status in results['source_status'].items():
        print(f"{index_name}:")
        print(f"  实时数据: {'OK' if status['realtime_success'] else 'FAIL'} (源: {status['realtime_source']})")
        print(f"  历史数据: {'OK' if status['historical_success'] else 'FAIL'} (源: {status['historical_source']})")
    
    return results

def test_specific_sources():
    """测试特定数据源的可用性"""
    print("\n" + "=" * 60)
    print("测试特定数据源可用性")
    print("=" * 60)
    
    test_cases = [
        ('上证指数', 'eastmoney'),
        ('上证指数', 'sina'),
        ('上证指数', 'yfinance'),
        ('恒生指数', 'yfinance'),
        ('恒生指数', 'eastmoney'),
        ('纳斯达克指数', 'yfinance'),
        ('纳斯达克指数', 'eastmoney'),
    ]
    
    for index_name, source in test_cases:
        print(f"\n测试 {index_name} - {source}")
        is_healthy = smart_source._check_source_health(source, index_name)
        print(f"健康状态: {'OK' if is_healthy else 'FAIL'}")

if __name__ == "__main__":
    try:
        results = test_all_indices()
        test_specific_sources()
        
        # 计算成功率
        total_indices = len(INDEX_MAPPING)
        success_count = len(results['success'])
        success_rate = (success_count / total_indices) * 100
        
        print(f"\n总体成功率: {success_rate:.1f}% ({success_count}/{total_indices})")
        
        if success_rate >= 80:
            print("INFO: 智能数据源选择功能运行良好！")
        elif success_rate >= 60:
            print("WARN: 智能数据源选择功能基本可用，但需要优化")
        else:
            print("ERROR: 智能数据源选择功能需要修复")
            
    except Exception as e:
        print(f"测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()