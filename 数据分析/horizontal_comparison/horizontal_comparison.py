# -*- coding: utf-8 -*-
"""
横向对比：Equil (run1,2,3,4) vs Chessboard (run5,6,7,8,9,10,11)
生成 8 组对比：
1. run1 vs run5 (基准)
2. run2 vs run7 (仅路网恶化)
3. run3 vs run8 (仅人群涌入无调整)
4. run4 vs run6 (完全体)
5. run4 vs run9 (Equil完全体 vs Chess仅时间调整)
6. run3 vs run10 (Equil人群涌入 vs Chess仅严厉惩罚)
7. run3 vs run9 (Equil最差 vs Chess最优)
8. run4 vs run11 (Equil完全体 vs Chess其他控制)

每个对比生成得分折线图、出发时间直方图（若 trips 存在），以及两个 run 各自的热力图。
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
    """
    times = []
    for f in trips_files:
        df = pd.read_csv(f, sep=';')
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

# ======================== 主程序：横向对比 ========================
if __name__ == '__main__':
    # ========== 定义 Equil runs ==========
    equil_runs = {
        'run1': {
            'score': 'equil/output_run1_it50/scorestats.txt',
            'trips': 'equil/output_run1_it50/output_trips.csv.gz',
            'events': 'equil/output_run1_it50/ITERS/it.50/50.events.xml.gz',
            'network': 'equil/network.xml',
            'name': 'Equil Run1 (Base)'
        },
        'run2': {
            'score': 'equil/output_run2/scorestats.txt',
            'trips': 'equil/output_run2/output_trips.csv.gz',
            'events': 'equil/output_run2/ITERS/it.50/50.events.xml.gz',
            'network': 'equil/network_mod1.xml',
            'name': 'Equil Run2 (Network degradation)'
        },
        'run3': {
            'score': 'equil/output_run3/scorestats.txt',
            'trips': 'equil/output_run3/output_trips.csv.gz',
            'events': 'equil/output_run3/ITERS/it.50/50.events.xml.gz',
            'network': 'equil/network_mod1.xml',
            'name': 'Equil Run3 (Crowd influx)'
        },
        'run4': {
            'score': 'equil/output_run4/scorestats.txt',
            'trips': 'equil/output_run4/output_trips.csv.gz',
            'events': 'equil/output_run4/ITERS/it.50/50.events.xml.gz',
            'network': 'equil/network_mod1.xml',
            'name': 'Equil Run4 (Full: penalty+time)'
        }
    }

    # ========== 定义 Chessboard runs ==========
    chess_runs = {
        'run5': {
            'score': 'chessboard/output_run5_it50/scorestats.txt',
            'trips': 'chessboard/output_run5_it50/output_trips.csv.gz',
            'events': 'chessboard/output_run5_it50/ITERS/it.50/50.events.xml.gz',
            'network': 'chessboard/network.xml',
            'name': 'Chess Run5 (Base)'
        },
        'run6': {
            'score': 'chessboard/output_run6/scorestats.txt',
            'trips': 'chessboard/output_run6/output_trips.csv.gz',
            'events': 'chessboard/output_run6/ITERS/it.50/50.events.xml.gz',
            'network': 'chessboard/network_mod.xml',
            'name': 'Chess Run6 (Full: penalty+time)'
        },
        'run7': {
            'score': 'chessboard/output_run7/scorestats.txt',
            'trips': 'chessboard/output_run7/output_trips.csv.gz',
            'events': 'chessboard/output_run7/ITERS/it.50/50.events.xml.gz',
            'network': 'chessboard/network_mod.xml',
            'name': 'Chess Run7 (Network degradation)'
        },
        'run8': {
            'score': 'chessboard/output_run8/scorestats.txt',
            'trips': 'chessboard/output_run8/output_trips.csv.gz',
            'events': 'chessboard/output_run8/ITERS/it.50/50.events.xml.gz',
            'network': 'chessboard/network_mod.xml',
            'name': 'Chess Run8 (Crowd influx)'
        },
        'run9': {
            'score': 'chessboard/output_run9/scorestats.txt',
            'trips': 'chessboard/output_run9/output_trips.csv.gz',
            'events': 'chessboard/output_run9/ITERS/it.50/50.events.xml.gz',
            'network': 'chessboard/network_mod.xml',
            'name': 'Chess Run9 (Time adjust only)'
        },
        'run10': {
            'score': 'chessboard/output_run10/scorestats.txt',
            'trips': 'chessboard/output_run10/output_trips.csv.gz',
            'events': 'chessboard/output_run10/ITERS/it.50/50.events.xml.gz',
            'network': 'chessboard/network_mod.xml',
            'name': 'Chess Run10 (Heavy penalty only)'
        },
        'run11': {
            'score': 'chessboard/output_run11/scorestats.txt',
            'trips': 'chessboard/output_run11/output_trips.csv.gz',
            'events': 'chessboard/output_run11/ITERS/it.50/50.events.xml.gz',
            'network': 'chessboard/network_mod.xml',
            'name': 'Chess Run11 (Other control)'
        }
    }

    # 8 组横向对比 (equil_key, chess_key, prefix)
    comparisons = [
        ('run1', 'run5', 'eq_run1_vs_ch_run5'),
        ('run2', 'run7', 'eq_run2_vs_ch_run7'),
        ('run3', 'run8', 'eq_run3_vs_ch_run8'),
        ('run4', 'run6', 'eq_run4_vs_ch_run6'),
        ('run4', 'run9', 'eq_run4_vs_ch_run9'),
        ('run3', 'run10', 'eq_run3_vs_ch_run10'),
        ('run3', 'run9', 'eq_run3_vs_ch_run9'),
        ('run4', 'run11', 'eq_run4_vs_ch_run11')
    ]

    for eq_key, ch_key, prefix in comparisons:
        print(f"正在生成横向对比: {eq_key} (Equil) vs {ch_key} (Chess)")

        # 1. 得分折线图
        plot_score_comparison(
            [equil_runs[eq_key]['score'], chess_runs[ch_key]['score']],
            [equil_runs[eq_key]['name'], chess_runs[ch_key]['name']],
            f'horizontal_{prefix}_score.png'
        )

        # 2. 出发时间直方图（需要两个 trips 文件都存在）
        try:
            plot_departure_comparison(
                [equil_runs[eq_key]['trips'], chess_runs[ch_key]['trips']],
                [equil_runs[eq_key]['name'], chess_runs[ch_key]['name']],
                f'horizontal_{prefix}_departure.png'
            )
        except Exception as e:
            print(f"跳过出发时间直方图 {eq_key} vs {ch_key}: {e}")

        # 3. 热力图（分别生成两个 run 的热力图）
        for r, data in [(eq_key, equil_runs), (ch_key, chess_runs)]:
            try:
                plot_network_heatmap(
                    data[r]['network'],
                    data[r]['events'],
                    data[r]['name'],
                    f'horizontal_{r}_heatmap.png'
                )
            except Exception as e:
                print(f"跳过热力图 {r}: {e}")

    print("所有横向对比已完成。")
