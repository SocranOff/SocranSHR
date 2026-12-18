from datetime import date
from io import BytesIO
from threading import Lock

from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator

chart_lock = Lock()


def make_chart(daily):
    dates = sorted(daily)
    values = [daily[day] for day in dates]
    size = len(values)
    x = range(size)
    with chart_lock, BytesIO() as buffer:
        figure = Figure(figsize=(8, 4.6), dpi=135, layout="constrained")
        try:
            ax = figure.subplots()
            blue = "#1868df"
            ax.plot(x, values, color=blue, linewidth=2.3, marker="o",
                    markersize=7 if size < 25 else 3, clip_on=False)
            ax.fill_between(x, values, color=blue, alpha=0.12)
            ax.set_ylim(0, max(1, max(values) * 1.15))
            ax.yaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
            ticks = []
            for i in range(6):
                position = round(i * (size - 1) / 5)
                if position not in ticks:
                    ticks.append(position)
            fmt = "%d.%m" if size < 365 else "%d.%m.%y"
            labels = []
            for position in ticks:
                day = date.fromisoformat(dates[position])
                labels.append(day.strftime(fmt))
            ax.set_xticks(ticks, labels)
            ax.set_title("Динамика переходов", fontsize=19, pad=14)
            ax.set_xlabel("Дата", fontsize=14)
            ax.set_ylabel("Переходы", fontsize=14)
            ax.tick_params(labelsize=12, length=0, pad=8)
            ax.set_axisbelow(True)
            ax.grid(color="#e5ebf4")
            ax.spines[:].set_visible(False)
            figure.savefig(buffer, format="png", facecolor="white")
            return buffer.getvalue()
        finally:
            figure.clear()
