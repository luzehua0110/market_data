import dash
from dash import dcc, html, Input, Output, callback
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import dash_bootstrap_components as dbc

from data_fetcher import MarketDataFetcher
from indicators import TechnicalIndicators
from diagnosis import MarketDiagnosis
from config import WEB_CONFIG, INDEX_MAPPING, SYSTEM_CONFIG

# 初始化应用
app = dash.Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
app.title = WEB_CONFIG['title']

# 初始化组件
data_fetcher = MarketDataFetcher()
diagnosis_engine = MarketDiagnosis()

# 应用布局
app.layout = dbc.Container([
    # 标题栏
    dbc.Row([
        dbc.Col([
            html.H1("大盘数据展示与诊断系统", className="text-center mb-4"),
        ])
    ]),

    # 控制栏
    dbc.Row([
        dbc.Col(
            [
                dcc.Dropdown(
                    id='data-source-dropdown',
                    options=[
                        {'label': '腾讯', 'value': 'tencent'},
                        {'label': '新浪', 'value': 'sina'},
                        {'label': '雅虎', 'value': 'yahoo'},
                    ],
                    value='tencent',
                    style={'width': '150px', 'marginRight': '20px'}
                ),
                dcc.Dropdown(
                    id='index-dropdown',
                    options=[{'label': k, 'value': k} for k, v in INDEX_MAPPING.items()],
                    value='上证指数',
                    style={'width': '200px'}
                ),
            ],
            width=12,
            className="d-flex justify-content-center"
        )
    ], className="mb-2"),

    dbc.Row([dbc.Col(html.Hr())]),
    
    # 实时数据卡片
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H4("实时行情", className="mb-0")),
                dbc.CardBody([
                    html.Div(id="realtime-data")
                ])
            ])
        ], width=12)
    ], className="mb-4"),
    
    # 诊断结果卡片
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H4("市场诊断", className="mb-0")),
                dbc.CardBody([
                    html.Div(id="diagnosis-result")
                ])
            ])
        ], width=12)
    ], className="mb-4"),
    
    # 图表区域
    dbc.Row([
        # K线图
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H5("价格走势图", className="mb-0")),
                dbc.CardBody([
                    dcc.Graph(id="candlestick-chart")
                ])
            ])
        ], width=8),
        
        # 技术指标
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H5("技术指标", className="mb-0")),
                dbc.CardBody([
                    html.Div(id="technical-indicators")
                ])
            ])
        ], width=4)
    ], className="mb-4"),
    
    # 成交量和其他指标
    dbc.Row([
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H5("成交量分析", className="mb-0")),
                dbc.CardBody([
                    dcc.Graph(id="volume-chart")
                ])
            ])
        ], width=6),
        
        dbc.Col([
            dbc.Card([
                dbc.CardHeader(html.H5("技术指标图", className="mb-0")),
                dbc.CardBody([
                    dcc.Graph(id="indicators-chart")
                ])
            ])
        ], width=6)
    ], className="mb-4"),
    
    # 自动刷新组件
    dcc.Interval(
        id='interval-component',
        interval=SYSTEM_CONFIG['data_update_interval'] * 1000,  # 转换为毫秒
        n_intervals=0
    ),
    
    # 数据存储
    dcc.Store(id='market-data-store'),
    dcc.Store(id='diagnosis-store')
    
], fluid=True)



from callbacks import register_callbacks

# 注册回调
register_callbacks(app)

if __name__ == '__main__':
    import socket
    import argparse

    def find_available_port(start_port):
        port = start_port
        while port <= 65535:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                if s.connect_ex(('127.0.0.1', port)) != 0:
                    return port
            port += 1
        raise ConnectionError("没有找到可用的端口 (在 65535 以下)")

    parser = argparse.ArgumentParser(description='大盘数据展示与诊断系统')
    parser.add_argument('--port', type=int, help='指定应用运行的端口')
    args = parser.parse_args()

    config_port = SYSTEM_CONFIG.get('port', 8050)
    start_port = args.port if args.port is not None else config_port

    try:
        final_port = find_available_port(start_port)
        print(f"服务正在启动，请在浏览器中访问: http://127.0.0.1:{final_port}")
        app.run(host='127.0.0.1', port=final_port, debug=True)
    except ConnectionError as e:
        print(f"错误: {e}")
        exit(1)