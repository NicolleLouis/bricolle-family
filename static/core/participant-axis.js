const chart = document.querySelector("[data-participant-axis]");
const participants = Array.from(chart.querySelectorAll("[data-axis-participant]"), (marker) => ({
    marker,
    label: marker.querySelector(".participant-axis-label"),
}));

function layoutLabels() {
    const chartBounds = chart.getBoundingClientRect();
    const laneSpacing = 12;
    const lanes = [];

    for (const participant of participants) {
        const { marker, label } = participant;
        const position = marker.getBoundingClientRect().left - chartBounds.left;
        const labelBounds = label.getBoundingClientRect();
        const labelWidth = labelBounds.width;
        const left = Math.max(0, Math.min(position - labelWidth / 2, chartBounds.width - labelWidth));
        const right = left + labelWidth;

        let lane = lanes.find((candidate) => candidate.right + laneSpacing <= left);
        if (!lane) {
            lane = { right: 0, height: 0, markers: [] };
            lanes.push(lane);
        }
        lane.right = right;
        lane.height = Math.max(lane.height, labelBounds.height);
        lane.markers.push(marker);
        label.style.setProperty("--label-shift", `${left + labelWidth / 2 - position}px`);
    }

    let height = 16;
    for (const lane of lanes) {
        for (const marker of lane.markers) {
            marker.style.setProperty("--stem-height", `${height}px`);
        }
        height += lane.height + laneSpacing;
    }
    chart.style.setProperty("--chart-height", `${height}px`);
}

layoutLabels();
let previousWidth = chart.clientWidth;
new ResizeObserver(() => {
    if (chart.clientWidth !== previousWidth) {
        previousWidth = chart.clientWidth;
        layoutLabels();
    }
}).observe(chart);
document.fonts.ready.then(layoutLabels);
