# -*- coding: utf-8 -*-
"""
Chessboard 纵向对比脚本
生成 6 组对比：
1. run5 vs run6 (基准 vs 完全体)
2. run5 vs run9 (基准 vs 仅时间调整)
3. run5 vs run10 (基准 vs 仅严厉惩罚)
4. run7 vs run8 (仅路网恶化 vs 仅人群涌入)
5. run8 vs run6 (人群涌入无调整 vs 完全体)
6. run9 vs run6 (仅时间调整 vs 完全体)

每个对比会生成：
- 得分折线图
- 出发时间直方图（若 trips 文件存在）
- 两个 run 各自的路网热力图（若 events 文件存在）
"""

import pandas as pd
import matplotlib.pyplot as plt
import gzip
from lxml import etree

# ======================== 通用设置 ========================
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# ======================== 1. 折线图 ========================
def plot_score_comparison(score_files, labels, output_file):
    """
    绘制多个 run 的平均得分折线图
    score_files: list of file paths to scorestats.txt
    labels: list of labels
    output_file: output image file name
    """
    plt.figure(figsize=(10, 6))
    for path, label in zip(score_files, labels):
        df = pd.read_csv(path, sep='\s+')
        iter_col = df.columns[0]   # 第一列是迭代次数
        score_col = df.columns[1]  # 第二列是平均得分
        plt.plot(df[iter_col], df[score_col], marker='o', label=label, linewidth=2)

    plt.xlabel('Iteration')
    plt.ylabel('Average Score')
    plt.title('Average Score Evolution')
    plt.legend()
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.show()

# ======================== 2. 出发时间直方图 ========================
def plot_departure_comparison(trips_files, labels, output_file, bins=range(16, 21)):
    """
    绘制两个 run 的出发时间直方图并排对比
    trips_files: list of two file paths to output_trips.csv.gz
    labels: list of two labels
    output_file: output image file name
    bins: 时间区间（小时），默认 16-20 点
    """
    times = []
    for f in trips_files:
        df = pd.read_csv(f, sep=';')
        # 将 dep_time (HH:MM:SS) 转换为小时数
        df['dep_hour'] = pd.to_timedelta(df['dep_time']).dt.total_seconds() / 3600.0
        times.append(df['dep_hour'])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    ax1.hist(times[0], bins=bins, edgecolor='black', alpha=0.7, color='skyblue')
    ax1.set_xlabel('Departure Time (hour)')
    ax1.set_ylabel('Number of Trips')
    ax1.set_title(labels[0])
    ax1.set_xticks(bins)
    ax1.grid(axis='y', linestyle='--', alpha=0.7)

    ax2.hist(times[1], bins=bins, edgecolor='black', alpha=0.7, color='salmon')
    ax2.set_xlabel('Departure Time (hour)')
    ax2.set_ylabel('Number of Trips')
    ax2.set_title(labels[1])
    ax2.set_xticks(bins)
    ax2.grid(axis='y', linestyle='--', alpha=0.7)

    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.show()

# ======================== 3. 路网热力图 ========================
def plot_network_heatmap(network_file, events_file, title, output_file, time_window=(66600, 70200)):
    """
    绘制单个路网的热力图，链路颜色根据进入车辆数映射
    network_file: path to network.xml
    events_file: path to events.xml.gz (最后一次迭代)
    title: 图标题
    output_file: 输出图片文件名
    time_window: (start_sec, end_sec) 默认 18:30-19:30
    """
    # 解析网络
    tree = etree.parse(network_file)
    root = tree.getroot()
    nodes = {}
    for node in root.findall('nodes/node'):
        node_id = node.get('id')
        x = float(node.get('x'))
        y = float(node.get('y'))
        nodes[node_id] = (x, y)

    links = []
    for link in root.findall('links/link'):
        link_id = link.get('id')
        from_node = link.get('from')
        to_node = link.get('to')
        links.append({
            'id': link_id,
            'coords': (nodes[from_node], nodes[to_node])
        })

    # 解析事件统计链路流量
    volume = {}
    context = etree.iterparse(gzip.open(events_file, 'rb'), events=('end',), tag='event')
    for event, elem in context:
        if elem.get('type') == 'entered link':
            time = float(elem.get('time'))
            if time_window[0] <= time <= time_window[1]:
                link_id = elem.get('link')
                volume[link_id] = volume.get(link_id, 0) + 1
        elem.clear()
        while elem.getprevious() is not None:
            del elem.getparent()[0]

    # 绘图
    fig, ax = plt.subplots(figsize=(12, 10))
    if volume:
        max_vol = max(volume.values())
    else:
        max_vol = 1
    norm = plt.Normalize(0, max_vol)
    cmap = plt.cm.hot_r

    for link in links:
        (x1, y1), (x2, y2) = link['coords']
        vol = volume.get(link['id'], 0)
        color = cmap(norm(vol))
        ax.plot([x1, x2], [y1, y2], color=color, linewidth=3, alpha=0.8)

    ax.set_aspect('equal')
    ax.set_title(title, fontsize=14)
    ax.set_xlabel('X coordinate')
    ax.set_ylabel('Y coordinate')

    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = plt.colorbar(sm, ax=ax, label='Number of vehicles (18:30-19:30)')
    cbar.ax.tick_params(labelsize=10)

    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.show()

# ======================== 主程序：Chessboard 纵向对比 ========================
if __name__ == '__main__':
    # 定义 chessboard 各 run 的路径（请根据实际文件夹名称调整）
    chess_runs = {
        'run5': {
            'score': 'chessboard/output_run5_it50/scorestats.txt',
            'trips': 'chessboard/output_run5_it50/output_trips.csv.gz',
            'events': 'chessboard/output_run5_it50/ITERS/it.50/50.events.xml.gz',
            'network': 'chessboard/network.xml',
            'name': 'Run5 (Base)'
        },
        'run6': {
            'score': 'chessboard/output_run6/scorestats.txt',
            'trips': 'chessboard/output_run6/output_trips.csv.gz',
            'events': 'chessboard/output_run6/ITERS/it.50/50.events.xml.gz',
            'network': 'chessboard/network_mod.xml',
            'name': 'Run6 (Full: heavy penalty + time adjust)'
        },
        'run7': {
            'score': 'chessboard/output_run7/scorestats.txt',
            'trips': 'chessboard/output_run7/output_trips.csv.gz',
            'events': 'chessboard/output_run7/ITERS/it.50/50.events.xml.gz',
            'network': 'chessboard/network_mod.xml',
            'name': 'Run7 (Network degradation only)'
        },
        'run8': {
            'score': 'chessboard/output_run8/scorestats.txt',
            'trips': 'chessboard/output_run8/output_trips.csv.gz',
            'events': 'chessboard/output_run8/ITERS/it.50/50.events.xml.gz',
            'network': 'chessboard/network_mod.xml',
            'name': 'Run8 (Crowd influx, no adjust)'
        },
        'run9': {
            'score': 'chessboard/output_run9/scorestats.txt',
            'trips': 'chessboard/output_run9/output_trips.csv.gz',
            'events': 'chessboard/output_run9/ITERS/it.50/50.events.xml.gz',
            'network': 'chessboard/network_mod.xml',
            'name': 'Run9 (Time adjust only)'
        },
        'run10': {
            'score': 'chessboard/output_run10/scorestats.txt',
            'trips': 'chessboard/output_run10/output_trips.csv.gz',
            'events': 'chessboard/output_run10/ITERS/it.50/50.events.xml.gz',
            'network': 'chessboard/network_mod.xml',
            'name': 'Run10 (Heavy penalty only)'
        },
        'run11': {
            'score': 'chessboard/output_run11/scorestats.txt',
            'trips': 'chessboard/output_run11/output_trips.csv.gz',
            'events': 'chessboard/output_run11/ITERS/it.50/50.events.xml.gz',
            'network': 'chessboard/network_mod.xml',
            'name': 'Run11 (Other control)'
        }
    }

    # 6 组纵向对比 (A, B, prefix)
    comparisons = [
        ('run5', 'run6', 'run5_vs_run6'),
        ('run5', 'run9', 'run5_vs_run9'),
        ('run5', 'run10', 'run5_vs_run10'),
        ('run7', 'run8', 'run7_vs_run8'),
        ('run8', 'run6', 'run8_vs_run6'),
        ('run9', 'run6', 'run9_vs_run6')
    ]

    for a, b, prefix in comparisons:
        print(f"正在生成对比: {a} vs {b}")

        # 1. 得分折线图
        plot_score_comparison(
            [chess_runs[a]['score'], chess_runs[b]['score']],
            [chess_runs[a]['name'], chess_runs[b]['name']],
            f'chessboard_{prefix}_score.png'
        )

        # 2. 出发时间直方图（需要两个 trips 文件都存在）
        try:
            plot_departure_comparison(
                [chess_runs[a]['trips'], chess_runs[b]['trips']],
                [chess_runs[a]['name'], chess_runs[b]['name']],
                f'chessboard_{prefix}_departure.png'
            )
        except Exception as e:
            print(f"跳过出发时间直方图 {a} vs {b}: {e}")

        # 3. 热力图（分别生成两个 run 的热力图）
        for r in [a, b]:
            try:
                plot_network_heatmap(
                    chess_runs[r]['network'],
                    chess_runs[r]['events'],
                    chess_runs[r]['name'],
                    f'chessboard_{r}_heatmap.png'
                )
            except Exception as e:
                print(f"跳过热力图 {r}: {e}")

    print("所有 Chessboard 纵向对比已完成。")
