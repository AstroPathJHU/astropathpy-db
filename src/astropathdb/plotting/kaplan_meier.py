"""
Class for plotting a Kaplan-Meier curve
"""

from typing import Optional, List
import pandas as pd
from matplotlib.axes import Axes
import matplotlib.pyplot as plt


class KaplanMeierPlot:
    """
    Class for plotting a Kaplan-Meier curve
    """

    def __init__(
        self,
        survival_data: pd.DataFrame,
        time_col: str,
        event_col: str,
        title: str,
        xlabel: str,
        ylabel: str,
        group_labels: List[str],
        color_palette: List[str],
        ax: Optional[Axes] = None,
    ):
        self.survival_data = survival_data
        self.time_col = time_col
        self.event_col = event_col
        self.title = title
        self.xlabel = xlabel
        self.ylabel = ylabel
        self.group_labels = group_labels
        self.color_palette = color_palette
        self.ax = ax

        self._sanity_check()

    def _sanity_check(self) -> None:
        """
        Check that the survival data has the necessary columns
        """
        columns = list(self.survival_data.columns.values)
        assert (
            self.time_col in columns
        ), f"Column {self.time_col} not present in survival data"
        assert (
            self.event_col in columns
        ), f"Column {self.event_col} not present in survival data"

        # check that a color is provided for each group
        num_groups = len(self.survival_data["group"].unique())
        assert num_groups == len(
            self.color_palette
        ), "Number of colors must match number of groups"

    def _calculate_survival(self, patient_group: pd.DataFrame) -> pd.DataFrame:
        """
        Calculate the survival curve for a group of patients
        """
        #
        patient_group.sort_values(self.time_col, inplace=True)
        times = []
        estimates = []
        total_patients = patient_group.shape[0]
        num_surviving = total_patients
        times.append(0)
        estimates.append(1)
        for i, row in patient_group.iterrows():
            time = row[self.time_col]
            event = row[self.event_col]
            if event == 0:
                num_surviving -= 1
                times.append(time)
                estimates.append(num_surviving / patient_group.shape[0])
        times.append(patient_group[self.time_col].max())
        estimates.append(estimates[-1])
        return pd.DataFrame({"time": times, "survival": estimates})

    def plot(self) -> Axes:
        """
        Plot the Kaplan-Meier curve
        """
        if self.ax is None:
            fig, ax = plt.subplots()
        else:
            ax = self.ax
        # add some padding to the top of the plot
        ax.set_ylim(bottom=0, top=1.1)
        groups = self.survival_data["group"].unique()
        groups.sort()
        yticks = plt.gca().get_yticks().tolist()
        # for some reason this creates some weird floating point errors
        # so we need to round to 1 decimal place
        for i, ytick in enumerate(yticks):
            yticks[i] = round(ytick, 1)
        # don't display the top ytick so the display is cleaner and
        # the y range is 0-1
        yticks[-1] = ""
        ax.set_yticklabels(yticks)
        for group, color, label in zip(
            groups, self.color_palette, self.group_labels
        ):
            group_data = self.survival_data[
                self.survival_data["group"] == group
            ]
            survival_curve = self._calculate_survival(group_data)
            ax.plot(
                survival_curve["time"].values,
                survival_curve["survival"].values,
                label=label,
                color=color,
                drawstyle="steps-post",
            )
        ax.legend()

        ax.set_title(self.title)
        ax.set_xlabel(self.xlabel)
        ax.set_ylabel(self.ylabel)

        return ax


def plot_kaplan_meier(
    survival_data: pd.DataFrame,
    time_col: str,
    event_col: str,
    title: str,
    xlabel: str,
    ylabel: str,
    group_labels: List[str],
    color_palette: List[str],
    ax: Optional[Axes] = None,
) -> Axes:
    """
    Plot a Kaplan-Meier curve
    """
    kaplan_meier_plot = KaplanMeierPlot(
        survival_data,
        time_col,
        event_col,
        title,
        xlabel,
        ylabel,
        group_labels,
        color_palette,
        ax,
    )
    return kaplan_meier_plot.plot()
