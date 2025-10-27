from dash import dcc, html, Input, Output
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import dash_bootstrap_components as dbc

from data_fetcher import MarketDataFetcher
from indicators import TechnicalIndicators
from diagnosis import MarketDiagnosis
from config import SYSTEM_CONFIG
from smart_data_source import smart_source

data_fetcher = MarketDataFetcher()
diagnosis_engine = MarketDiagnosis()

def register_callbacks(app):
    @app.callback(
        [Output('market-data-store', 'data'),
         Output('diagnosis-store', 'data')],
        [Input('interval-component', 'n_intervals'),
         Input('index-dropdown', 'value'),
         Input('data-source-dropdown', 'value')]
    )
    def update_data(n, index_name, data_source):
        """更新市场数据和诊断结果"""
        try:
            # 使用智能数据源获取实时数据
            realtime_data = smart_source.get_realtime_data_smart(index_name)
            
            # 使用智能数据源获取历史数据
            historical_data = smart_source.get_historical_data_smart(index_name, SYSTEM_CONFIG['history_days'])
            
            # 如果智能数据源失败，回退到原始方法
            if not realtime_data:
                print(f"智能数据源获取实时数据失败，回退到原始方法")
                realtime_data = data_fetcher.get_realtime_data(index_name)
            
            if historical_data is None or historical_data.empty:
                print(f"智能数据源获取历史数据失败，回退到原始方法")
                historical_data = data_fetcher.get_historical_data(index_name, SYSTEM_CONFIG['history_days'])
            
            if historical_data is None or historical_data.empty:
                print(f"所有数据源都无法获取 {index_name} 的历史数据")
                return None, None
            
            # 计算技术指标
            df_with_indicators = TechnicalIndicators.calculate_all_indicators(historical_data)
            
            # 进行诊断
            diagnosis_result = diagnosis_engine.comprehensive_diagnosis(df_with_indicators, realtime_data)
            
            return df_with_indicators.to_dict('records'), diagnosis_result
            
        except Exception as e:
            print(f"数据更新错误: {e}")
            return None, None

    @app.callback(
        Output('realtime-data', 'children'),
        [Input('diagnosis-store', 'data')]
    )
    def update_realtime_display(diagnosis_data):
        """更新实时数据显示"""
        if not diagnosis_data:
            return html.Div("正在加载数据...", className="text-muted")
        
        realtime_data = diagnosis_data.get('realtime_data')
        return create_realtime_display(realtime_data)

    @app.callback(
        Output('diagnosis-result', 'children'),
        [Input('diagnosis-store', 'data')]
    )
    def update_diagnosis_display(diagnosis_data):
        """更新诊断结果显示"""
        if not diagnosis_data:
            return html.Div("正在分析中...", className="text-muted")
        
        return create_diagnosis_display(diagnosis_data)

    @app.callback(
        Output('technical-indicators', 'children'),
        [Input('market-data-store', 'data')]
    )
    def update_technical_indicators(market_data):
        """更新技术指标显示"""
        if not market_data:
            return html.Div("正在计算指标...", className="text-muted")
        
        df = pd.DataFrame(market_data)
        if df.empty:
            return html.Div("暂无数据", className="text-muted")
        
        latest_indicators = TechnicalIndicators.get_latest_indicators(df)
        return create_technical_indicators_display(latest_indicators)

    @app.callback(
        Output('candlestick-chart', 'figure'),
        [Input('market-data-store', 'data'),
         Input('diagnosis-store', 'data')]
    )
    def update_candlestick_chart(market_data, diagnosis_data):
        """更新K线图"""
        try:
            if not market_data:
                return go.Figure()
            
            df = pd.DataFrame(market_data)
            if df.empty or len(df) < 2:
                return go.Figure()
            
            # 安全获取指数名称
            if diagnosis_data and diagnosis_data.get('realtime_data'):
                index_name = diagnosis_data.get('realtime_data', {}).get('name', '指数')
            else:
                index_name = '指数'
            
            # 只显示最近60天的数据
            df_recent = df.tail(60)
            
            fig = make_subplots(rows=1, cols=1)
            
            # K线图
            fig.add_trace(go.Candlestick(
                x=df_recent['date'],
                open=df_recent['open'],
                high=df_recent['high'],
                low=df_recent['low'],
                close=df_recent['close'],
                name=index_name
            ))
            
            # 添加移动平均线
            for period in [5, 10, 20]:
                ma_col = f'MA{period}'
                if ma_col in df_recent.columns:
                    fig.add_trace(go.Scatter(
                        x=df_recent['date'],
                        y=df_recent[ma_col],
                        mode='lines',
                        name=f'{period}日均线',
                        line=dict(width=1)
                    ))
            
            fig.update_layout(
                title=f"{index_name}K线图",
                xaxis_title="日期",
                yaxis_title="价格",
                height=600,
                showlegend=True,
                xaxis=dict(
                    tickformat='%Y年%m月%d日',
                    tickangle=45
                )
            )
            
            return fig
        except Exception as e:
            print(f"K线图更新错误: {e}")
            return go.Figure().add_annotation(
                text=f"图表加载失败: {str(e)}",
                xref="paper", yref="paper",
                x=0.5, y=0.5, showarrow=False
            )

    @app.callback(
        Output('volume-chart', 'figure'),
        [Input('market-data-store', 'data'),
         Input('diagnosis-store', 'data')]
    )
    def update_volume_chart(market_data, diagnosis_data):
        """更新成交量图"""
        try:
            if not market_data:
                return go.Figure()
            
            df = pd.DataFrame(market_data)
            if df.empty or 'volume' not in df.columns:
                return go.Figure()
            
            # 安全获取指数名称
            if diagnosis_data and diagnosis_data.get('realtime_data'):
                index_name = diagnosis_data.get('realtime_data', {}).get('name', '指数')
            else:
                index_name = '指数'
            
            df_recent = df.tail(60)
            
            fig = go.Figure()
            
            # 成交量柱状图
            colors = ['red' if close >= open else 'green' 
                      for close, open in zip(df_recent['close'], df_recent['open'])]
            
            fig.add_trace(go.Bar(
                x=df_recent['date'],
                y=df_recent['volume'],
                name='成交量',
                marker_color=colors
            ))
            
            # 成交量均线
            if 'VOL_MA5' in df_recent.columns:
                fig.add_trace(go.Scatter(
                    x=df_recent['date'],
                    y=df_recent['VOL_MA5'],
                    mode='lines',
                    name='成交量5日均线',
                    line=dict(color='orange', width=2)
                ))
            
            fig.update_layout(
                title=f"{index_name}成交量分析",
                xaxis_title="日期",
                yaxis_title="成交量",
                height=450,
                xaxis=dict(
                    tickformat='%Y年%m月%d日',
                    tickangle=45
                )
            )
            
            return fig
        except Exception as e:
            print(f"成交量图更新错误: {e}")
            return go.Figure().add_annotation(
                text=f"成交量图加载失败: {str(e)}",
                xref="paper", yref="paper",
                x=0.5, y=0.5, showarrow=False
            )

    @app.callback(
        Output('indicators-chart', 'figure'),
        [Input('market-data-store', 'data'),
         Input('diagnosis-store', 'data')]
    )
    def update_indicators_chart(market_data, diagnosis_data):
        """更新技术指标图"""
        try:
            if not market_data:
                return go.Figure()
            
            df = pd.DataFrame(market_data)
            if df.empty:
                return go.Figure()
                
            # 安全获取指数名称
            if diagnosis_data and diagnosis_data.get('realtime_data'):
                index_name = diagnosis_data.get('realtime_data', {}).get('name', '指数')
            else:
                index_name = '指数'
            
            df_recent = df.tail(60)
            
            fig = make_subplots(
                rows=2, cols=1,
                subplot_titles=('相对强弱指数(RSI)', 'MACD指标'),
                vertical_spacing=0.1
            )
            
            # RSI
            if 'RSI' in df_recent.columns:
                fig.add_trace(go.Scatter(
                    x=df_recent['date'],
                    y=df_recent['RSI'],
                    mode='lines',
                    name='相对强弱指数',
                    line=dict(color='blue')
                ), row=1, col=1)
                
                # RSI超买超卖线
                fig.add_hline(y=70, line_dash="dash", line_color="red", row=1, col=1)
                fig.add_hline(y=30, line_dash="dash", line_color="green", row=1, col=1)
            
            # MACD
            if all(col in df_recent.columns for col in ['MACD', 'Signal', 'Histogram']):
                fig.add_trace(go.Scatter(
                    x=df_recent['date'],
                    y=df_recent['MACD'],
                    mode='lines',
                    name='MACD线',
                    line=dict(color='blue')
                ), row=2, col=1)
                
                fig.add_trace(go.Scatter(
                    x=df_recent['date'],
                    y=df_recent['Signal'],
                    mode='lines',
                    name='信号线',
                    line=dict(color='red')
                ), row=2, col=1)
                
                fig.add_trace(go.Bar(
                    x=df_recent['date'],
                    y=df_recent['Histogram'],
                    name='柱状图',
                    marker_color=['red' if x >= 0 else 'green' for x in df_recent['Histogram']]
                ), row=2, col=1)
            
            fig.update_layout(
                title=f"{index_name}技术指标图",
                height=500,
                showlegend=True,
                xaxis=dict(
                    tickformat='%Y年%m月%d日',
                    tickangle=45
                ),
                xaxis2=dict(
                    tickformat='%Y年%m月%d日',
                    tickangle=45
                )
            )
            
            return fig
        except Exception as e:
            print(f"技术指标图更新错误: {e}")
            return go.Figure().add_annotation(
                text=f"技术指标图加载失败: {str(e)}",
                xref="paper", yref="paper",
                x=0.5, y=0.5, showarrow=False
            )

def create_realtime_display(realtime_data):
    """创建实时数据显示"""
    if not realtime_data:
        return html.Div("暂无实时数据", className="text-muted")
    
    change_color = "success" if realtime_data.get('change', 0) >= 0 else "danger"
    change_icon = "↑" if realtime_data.get('change', 0) >= 0 else "↓"
    
    # 格式化时间为中文
    timestamp = realtime_data.get('timestamp', '')
    if timestamp:
        try:
            # 如果是datetime对象，转换为字符串
            if hasattr(timestamp, 'strftime'):
                timestamp_cn = timestamp.strftime('%Y年%m月%d日 %H:%M:%S')
            else:
                # 如果是字符串，尝试解析后转换
                from datetime import datetime
                dt = datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S')
                timestamp_cn = dt.strftime('%Y年%m月%d日 %H:%M:%S')
        except:
            timestamp_cn = timestamp
    else:
        timestamp_cn = '暂无'
    
    return dbc.Row([
        dbc.Col([
            html.H3(f"{realtime_data.get('name', '上证指数')}", className="mb-2"),
            html.H2(f"{realtime_data.get('current_price', 0):.1f}", className="mb-1"),
            html.P([
                html.Span(f"{change_icon} {realtime_data.get('change', 0):.1f} ", 
                         className=f"text-{change_color}"),
                html.Span(f"({realtime_data.get('change_pct', 0):.1f}%)", 
                         className=f"text-{change_color}")
            ], className="mb-0")
        ], width=3),
        
        dbc.Col([
            html.P([html.Strong("开盘: "), f"{realtime_data.get('open_price', 0):.1f}"], className="mb-1"),
            html.P([html.Strong("最高: "), f"{realtime_data.get('high_price', 0):.1f}"], className="mb-1"),
            html.P([html.Strong("最低: "), f"{realtime_data.get('low_price', 0):.1f}"], className="mb-1")
        ], width=3),
        
        dbc.Col([
            html.P([html.Strong("昨收: "), f"{realtime_data.get('prev_close', 0):.1f}"], className="mb-1"),
            html.P([html.Strong("成交量: "), f"{realtime_data.get('volume', 0):,}"], className="mb-1"),
            html.P([html.Strong("成交额: "), f"{realtime_data.get('amount', 0)/100000000:.1f}亿"], className="mb-1")
        ], width=3),
        
        dbc.Col([
            html.P([html.Strong("数据源: "), realtime_data.get('source', 'unknown')], className="mb-1"),
            html.P([html.Strong("更新时间: "), timestamp_cn], className="mb-1")
        ], width=3)
    ])

def create_diagnosis_display(diagnosis_result):
    """创建诊断结果显示"""
    if not diagnosis_result:
        return html.Div("暂无诊断数据", className="text-muted")
    
    score = diagnosis_result.get('comprehensive_score', 0)
    
    # 评分颜色
    if score >= 70:
        score_color = "success"
    elif score >= 50:
        score_color = "warning"
    else:
        score_color = "danger"
    
    return dbc.Row([
        dbc.Col([
            html.H4("综合评分", className="mb-2"),
            html.H2(f"{score:.0f}", className=f"text-{score_color} mb-1"),
            html.P(diagnosis_result.get('recommendation', ''), className="mb-0")
        ], width=3),
        
        dbc.Col([
            html.H5("趋势分析", className="mb-2"),
            html.P(diagnosis_result.get('trend_analysis', {}).get('description', ''), className="mb-0")
        ], width=3),
        
        dbc.Col([
            html.H5("动量分析", className="mb-2"),
            html.P(diagnosis_result.get('momentum_analysis', {}).get('description', ''), className="mb-0")
        ], width=3),
        
        dbc.Col([
            html.H5("风险预警", className="mb-2"),
            html.P(diagnosis_result.get('risk_warning', {}).get('description', ''), className="mb-0")
        ], width=3)
    ])

def create_technical_indicators_display(latest_indicators):
    """创建技术指标显示"""
    if not latest_indicators:
        return html.Div("暂无指标数据", className="text-muted")
    
    technical = latest_indicators.get('technical', {})
    ma = latest_indicators.get('ma', {})
    
    indicators_list = []
    
    # RSI - 相对强弱指数
    rsi = technical.get('rsi')
    if pd.notna(rsi):
        rsi_color = "danger" if rsi > 70 or rsi < 30 else "success"
        rsi_desc = "超买" if rsi > 70 else "超卖" if rsi < 30 else "正常"
        indicators_list.append(
            html.Div([
                html.P([html.Strong("RSI (相对强弱指数): "), 
                       html.Span(f"{rsi:.1f}", className=f"text-{rsi_color}")], className="mb-1"),
                html.Small(f"状态: {rsi_desc} | 参考: >70超买，<30超卖，30-70正常区间", 
                          className="text-muted d-block mb-2")
            ])
        )
    
    # MACD - 指数平滑移动平均线
    macd = technical.get('macd')
    macd_signal = technical.get('macd_signal')
    if pd.notna(macd):
        macd_color = "success" if macd > 0 else "danger"
        macd_trend = "多头" if macd > macd_signal else "空头"
        indicators_list.append(
            html.Div([
                html.P([html.Strong("MACD (指数平滑移动平均线): "), 
                       html.Span(f"{macd:.3f}", className=f"text-{macd_color}")], className="mb-1"),
                html.Small(f"趋势: {macd_trend} | 参考: MACD>0多头市场，<0空头市场，金叉买入，死叉卖出", 
                          className="text-muted d-block mb-2")
            ])
        )
    
    # 移动平均线
    ma_desc = {5: "短期", 10: "中短期", 20: "中期", 60: "长期"}
    for period in [5, 10, 20]:
        ma_value = ma.get(period)
        if pd.notna(ma_value):
            indicators_list.append(
                html.Div([
                    html.P([html.Strong(f"MA{period} ({ma_desc[period]}均线): "), f"{ma_value:.1f}"], className="mb-1"),
                    html.Small(f"参考: 价格在均线上方为多头，下方为空头，多条均线排列判断趋势强度", 
                              className="text-muted d-block mb-2")
                ])
            )
    
    # KDJ - 随机指标
    k = technical.get('k')
    d = technical.get('d')
    if pd.notna(k) and pd.notna(d):
        kdj_color = "danger" if k > 80 or k < 20 else "success"
        kdj_status = "超买" if k > 80 else "超卖" if k < 20 else "正常"
        kdj_signal = "金叉" if k > d else "死叉"
        indicators_list.append(
            html.Div([
                html.P([html.Strong("KDJ (随机指标): "), 
                       html.Span(f"K:{k:.1f} D:{d:.1f}", className=f"text-{kdj_color}")], className="mb-1"),
                html.Small(f"状态: {kdj_status} {kdj_signal} | 参考: >80超买，<20超卖，K线上穿D线金叉买入", 
                          className="text-muted d-block mb-2")
            ])
        )
    
    # 布林带
    bb_upper = technical.get('bb_upper')
    bb_lower = technical.get('bb_lower')
    bb_middle = technical.get('bb_middle')
    if pd.notna(bb_upper) and pd.notna(bb_lower):
        indicators_list.append(
            html.Div([
                html.P([html.Strong("布林带: "), 
                       f"上轨:{bb_upper:.1f} 中轨:{bb_middle:.1f} 下轨:{bb_lower:.1f}"], className="mb-1"),
                html.Small("参考: 价格触及上轨可能回调，触及下轨可能反弹，中轨为支撑阻力位", 
                          className="text-muted d-block mb-2")
            ])
        )
    
    return html.Div(indicators_list)