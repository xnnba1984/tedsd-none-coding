"""Figure of the full-length version of the article: rates of no drug use at discharge with all-None records dropped
or counted as no use.

Panel A: rates in 51 jurisdictions, 2018 to 2024, with all-None records dropped (convention F) and counted as no use in
Massachusetts and New Jersey (convention S1), with the ranks of the two states. Panel B: Massachusetts and New Jersey by
discharge year, 2015 to 2024, under the same two conventions. The script reads only aggregate files in RESULTS.
Orange = all-None records dropped, blue = counted as no use. Convention is also shown without color: dropped = open markers
and dashed lines, counted = filled markers and solid lines; marker shape gives the state in panel B (circle MA, square NJ).
The article figure was drawn with matplotlib 3.9.2. Writes figure_two_conventions.pdf (vector) and
figure_two_conventions.png (300 dpi) to RESULTS/figures.
"""
import sys
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import RESULTS

RD, OUT = RESULTS, RESULTS / 'figures'
plt.rcParams.update({'font.family': 'Arial', 'font.size': 8, 'axes.linewidth': 0.6, 'xtick.major.width': 0.6,
                     'ytick.major.width': 0.6, 'pdf.fonttype': 42, 'svg.fonttype': 'none'})
INK, MUTED, GRID, AX, OTHER = '#0b0b0b', '#4a4945', '#e4e3dc', '#b9b8ae', '#c9c8c0'
DROP_C, CNT_C = '#eb6834', '#2a78d6'
DASH = (0, (3.2, 1.6))


def style(ax, grid_axis='y'):
    for s in ['top', 'right']:
        ax.spines[s].set_visible(False)
    for s in ['left', 'bottom']:
        ax.spines[s].set_color(AX)
    ax.tick_params(colors=MUTED, labelsize=8)
    if grid_axis:
        ax.grid(axis=grid_axis, color=GRID, lw=0.6)
        ax.set_axisbelow(True)


def fx(v, k=1):
    s = f'{v:.{k}f}'
    return s.rstrip('0').rstrip('.') if '.' in s else s


def ordinal(n):
    return f'{n}{"th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")}'


R = pd.read_csv(RD / 'jurisdiction_rates_2018_2024.csv')
T = pd.read_csv(RD / 'ma_nj_trend_2015_2024.csv')
assert len(R) == 51 and sorted(T.year.unique()) == list(range(2015, 2025))
T['dropped'] = 100 * T.N_share_of_known
T['counted'] = 100 * (T.N_share_of_known * T.known + T.allnone) / (T.known + T.allnone)

fig = plt.figure(figsize=(7.0, 3.55))
axA = fig.add_axes([0.1, 0.2, 0.335, 0.68])
axB = fig.add_axes([0.585, 0.2, 0.3, 0.68])

# ---------------------------------------------------------------- panel A: 51 jurisdictions, 2018 to 2024
style(axA)
for _, r in R.iterrows():
    if r.STFIPS in (25, 34):
        continue
    axA.plot([0, 1], [100 * r.F_rate, 100 * r.S1_rate], color=OTHER, lw=0.6, zorder=1)
    axA.plot([0, 1], [100 * r.F_rate, 100 * r.S1_rate], 'o', color=OTHER, ms=2.2, zorder=1)
for s, nm in [(34, 'NJ'), (25, 'MA')]:
    r = R[R.STFIPS == s].iloc[0]
    y0, y1 = 100 * r.F_rate, 100 * r.S1_rate
    axA.plot([0, 1], [y0, y1], color=INK, lw=1.4, zorder=3, solid_capstyle='round')
    axA.plot(0, y0, 'o', color=DROP_C, ms=4.6, mfc='white', mec=DROP_C, mew=1.1, zorder=4)
    axA.plot(1, y1, 'o', color=CNT_C, ms=4.6, mec='white', mew=0.6, zorder=4)
    axA.text(-0.08, y0, f'{nm} {fx(y0)}% ({ordinal(int(r.F_rank))})', fontsize=8, color=INK, ha='right', va='center')
    axA.text(1.08, y1, f'{nm} {fx(y1)}% ({ordinal(int(r.S1_rank))})', fontsize=8, color=INK, ha='left', va='center')
axA.set_xlim(-0.95, 2.0)
axA.set_ylim(0, 100)
axA.set_xticks([0, 1])
axA.set_xticklabels(['Dropped', 'Counted as no use\nin MA and NJ'], fontsize=8, color=INK)
axA.set_xlabel('Handling of all-None discharge records', fontsize=8, color=INK, labelpad=6)
axA.set_yticks(range(0, 101, 20))
axA.set_ylabel('No use at discharge of the\nprimary drug at admission, %', fontsize=8, color=INK)
axA.spines['bottom'].set_visible(False)
axA.tick_params(axis='x', length=0)
fig.text(0.01, 0.955, f'A  {len(R)} jurisdictions, 2018 to 2024 (rank in parentheses)', fontsize=8, color=INK, ha='left', va='bottom')

# ---------------------------------------------------------------- panel B: Massachusetts and New Jersey by year
style(axB)
MARK = {'MA': 'o', 'NJ': 's'}
ends = {}
for st in ['NJ', 'MA']:
    d = T[T.state == st].sort_values('year')
    for conv, col, z in [('dropped', DROP_C, 2), ('counted', CNT_C, 3)]:
        if conv == 'dropped':
            axB.plot(d.year, d[conv], color=col, lw=1.2, ls=DASH, zorder=z)
            axB.plot(d.year, d[conv], MARK[st], ms=3.6, mfc='white', mec=col, mew=0.9, zorder=z + 0.5)
        else:
            axB.plot(d.year, d[conv], color=col, lw=1.3, zorder=z, solid_capstyle='round', solid_joinstyle='round')
            axB.plot(d.year, d[conv], MARK[st], color=col, ms=3.4, mec='white', mew=0.5, zorder=z + 0.5)
        ends[(st, conv)] = float(d[conv].iloc[-1])
# right-end labels; the two dropped series end within 1 point of each other, so their labels are spread apart with short leaders
lab_y = {k: v for k, v in ends.items()}
lo, hi = sorted([('MA', 'dropped'), ('NJ', 'dropped')], key=lambda k: ends[k])
mid = (ends[lo] + ends[hi]) / 2
lab_y[lo], lab_y[hi] = mid - 5, mid + 5
for (st, conv), y in lab_y.items():
    axB.plot([2024.15, 2024.45], [ends[(st, conv)], y], color=AX, lw=0.5, zorder=1)
    axB.text(2024.55, y, f'{st}, {conv}', fontsize=7.5, color=INK, ha='left', va='center')
axB.set_xlim(2014.6, 2024.4)
axB.set_ylim(0, 100)
axB.set_xticks([2015, 2018, 2021, 2024])
axB.set_yticks(range(0, 101, 20))
axB.set_ylabel('No use at discharge of the\nprimary drug at admission, %', fontsize=8, color=INK)
axB.set_xlabel('Discharge year', fontsize=8, color=INK)
axB.spines['bottom'].set_bounds(2014.6, 2024.4)
fig.text(0.485, 0.955, 'B  Massachusetts (MA) and New Jersey (NJ), 2015 to 2024', fontsize=8, color=INK, ha='left', va='bottom')
hand = [Line2D([0], [0], color=DROP_C, lw=1.2, ls=DASH, marker='o', ms=3.6, mfc='white', mec=DROP_C, mew=0.9),
        Line2D([0], [0], color=CNT_C, lw=1.3, marker='o', ms=3.4, mfc=CNT_C, mec='white', mew=0.5),
        Line2D([0], [0], marker='o', color='white', markerfacecolor=MUTED, markersize=4, lw=0),
        Line2D([0], [0], marker='s', color='white', markerfacecolor=MUTED, markersize=4, lw=0)]
fig.legend(hand, ['All-None records dropped', 'All-None records counted as no use', 'Massachusetts', 'New Jersey'],
           loc='lower left', bbox_to_anchor=(0.485, -0.01), ncol=2, frameon=False, fontsize=7.5, handletextpad=0.4,
           columnspacing=1.2, labelcolor=INK)

OUT.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT / 'figure_two_conventions.pdf', facecolor='white', metadata={'Creator': None, 'Producer': None, 'CreationDate': None})
fig.savefig(OUT / 'figure_two_conventions.png', dpi=300, facecolor='white', metadata={'Software': None})
plt.close(fig)
print('written', OUT / 'figure_two_conventions.pdf', OUT / 'figure_two_conventions.png', 'matplotlib', matplotlib.__version__)
