/** @odoo-module **/

import {
    Component,
    onMounted,
    onPatched,
    onWillStart,
    onWillUnmount,
    proxy,
    signal,
} from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";

const COLORS = [
    "#0B3C5D",
    "#D97706",
    "#10B981",
    "#3B82F6",
    "#8B5CF6",
    "#EF4444",
    "#64748B",
];

const STATE_COLORS = {
    draft: "#64748B",
    planned: "#D97706",
    in_progress: "#EF4444",
    done: "#10B981",
    cancelled: "#94A3B8",
};

function toIsoDate(date) {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, "0");
    const day = String(date.getDate()).padStart(2, "0");
    return `${year}-${month}-${day}`;
}

export class AtlasDashboard extends Component {
    static template = "atlas_dashboard.Dashboard";

    salesChartRef = signal.ref();
    categoryChartRef = signal.ref();
    interventionChartRef = signal.ref();

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");

        const today = new Date();
        const firstDay = new Date(today.getFullYear(), 0, 1);
        this.state = proxy({
            loading: true,
            error: null,
            data: null,
            period: "year",
            dateFrom: toIsoDate(firstDay),
            dateTo: toIsoDate(today),
        });

        this.charts = [];
        this.lastSignature = "";

        onWillStart(async () => {
            await this.loadData();
        });
        onMounted(() => this.renderCharts());
        onPatched(() => this.renderCharts());
        onWillUnmount(() => this.destroyCharts());
    }

    async loadData() {
        this.destroyCharts();
        this.state.loading = true;
        this.state.error = null;
        try {
            this.state.data = await this.orm.call(
                "atlas.dashboard",
                "get_dashboard_data",
                [this.state.dateFrom, this.state.dateTo]
            );
        } catch (error) {
            this.state.error = error.message || String(error);
        } finally {
            this.state.loading = false;
        }
    }

    async setPeriod(period) {
        const today = new Date();
        let from = new Date(today.getFullYear(), today.getMonth(), 1);
        if (period === "quarter") {
            from = new Date(
                today.getFullYear(),
                Math.floor(today.getMonth() / 3) * 3,
                1
            );
        } else if (period === "year") {
            from = new Date(today.getFullYear(), 0, 1);
        } else if (period === "all") {
            from = new Date(2020, 0, 1);
        }
        this.state.period = period;
        this.state.dateFrom = toIsoDate(from);
        this.state.dateTo = toIsoDate(today);
        await this.loadData();
    }

    async applyDates() {
        this.state.period = "custom";
        await this.loadData();
    }

    destroyCharts() {
        for (const chart of this.charts) {
            try {
                chart.destroy();
            } catch (error) {
                // Le canvas a peut-être déjà été retiré du DOM.
            }
        }
        this.charts = [];
        this.lastSignature = "";
    }

    renderCharts() {
        const salesEl = this.salesChartRef();
        const categoryEl = this.categoryChartRef();
        const interventionEl = this.interventionChartRef();
        if (
            this.state.loading ||
            !this.state.data ||
            !window.Chart ||
            !salesEl ||
            !categoryEl ||
            !interventionEl
        ) {
            return;
        }
        const data = this.state.data;
        const signature = JSON.stringify({
            period: data.period,
            sales: data.sales_by_month,
            categories: data.sales_by_category,
            states: data.interventions_by_state,
        });
        if (signature === this.lastSignature && this.charts.length) {
            return;
        }
        this.destroyCharts();
        this.lastSignature = signature;

        this.charts.push(
            new window.Chart(salesEl, {
                type: "bar",
                data: {
                    labels: data.sales_by_month.labels,
                    datasets: [
                        {
                            label: "Ventes (HT)",
                            data: data.sales_by_month.sales,
                            backgroundColor: "#0B3C5D",
                            borderRadius: 4,
                        },
                        {
                            label: "Achats (HT)",
                            data: data.sales_by_month.purchases,
                            backgroundColor: "#D97706",
                            borderRadius: 4,
                        },
                    ],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                        legend: { position: "bottom" },
                        tooltip: {
                            callbacks: {
                                label: (context) =>
                                    `${context.dataset.label} : ${this.formatMoney(
                                        context.parsed.y
                                    )}`,
                            },
                        },
                    },
                    scales: {
                        y: {
                            beginAtZero: true,
                            ticks: {
                                callback: (value) => this.formatCompact(value),
                            },
                        },
                    },
                },
            })
        );

        this.charts.push(
            new window.Chart(categoryEl, {
                type: "doughnut",
                data: {
                    labels: data.sales_by_category.labels,
                    datasets: [
                        {
                            data: data.sales_by_category.values,
                            backgroundColor: COLORS,
                            borderWidth: 0,
                        },
                    ],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: "62%",
                    plugins: {
                        legend: {
                            position: "bottom",
                            labels: { boxWidth: 12, font: { size: 11 } },
                        },
                        tooltip: {
                            callbacks: {
                                label: (context) =>
                                    `${context.label} : ${this.formatMoney(
                                        context.parsed
                                    )}`,
                            },
                        },
                    },
                },
            })
        );

        const stateKeys = ["draft", "planned", "in_progress", "done", "cancelled"];
        const stateLabels = {
            draft: "Brouillon",
            planned: "Planifiée",
            in_progress: "En cours",
            done: "Terminée",
            cancelled: "Annulée",
        };
        const stateValues = data.interventions_by_state.values;
        const stateColors = data.interventions_by_state.labels.map((label) => {
            const key = stateKeys.find((item) => stateLabels[item] === label);
            return STATE_COLORS[key] || "#64748B";
        });

        this.charts.push(
            new window.Chart(interventionEl, {
                type: "doughnut",
                data: {
                    labels: data.interventions_by_state.labels,
                    datasets: [
                        {
                            data: stateValues,
                            backgroundColor: stateColors,
                            borderWidth: 0,
                        },
                    ],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: "62%",
                    plugins: {
                        legend: {
                            position: "bottom",
                            labels: { boxWidth: 12, font: { size: 11 } },
                        },
                    },
                },
            })
        );
    }

    openKpi(kpi) {
        this.openModel(kpi.model, kpi.domain, kpi.label);
    }

    openAlert(alert) {
        this.openModel(alert.model, alert.domain, alert.title);
    }

    openModel(model, domain, name) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: name || "Documents",
            res_model: model,
            views: [
                [false, "list"],
                [false, "form"],
            ],
            domain: domain || [],
            target: "current",
        });
    }

    openRecord(model, resId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: model,
            res_id: resId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    openOrder(order) {
        this.openRecord("sale.order", order.id);
    }

    openIntervention(intervention) {
        this.openRecord("atlas.intervention", intervention.id);
    }

    openProduct(product) {
        this.openRecord("product.product", product.id);
    }

    openPartner(partner) {
        this.openRecord("res.partner", partner.id);
    }

    formatKpi(kpi) {
        if (!kpi) {
            return "—";
        }
        if (kpi.type === "money") {
            return this.formatMoney(kpi.value);
        }
        if (kpi.type === "percent") {
            return this.formatPercent(kpi.value);
        }
        if (kpi.type === "hours") {
            return `${this.formatNumber(kpi.value)} h`;
        }
        return this.formatNumber(kpi.value);
    }

    formatMoney(value) {
        const currency = this.state.data?.company?.currency || "MAD";
        try {
            return new Intl.NumberFormat("fr-MA", {
                style: "currency",
                currency,
                maximumFractionDigits: 2,
            }).format(Number(value) || 0);
        } catch (error) {
            return `${this.formatNumber(value)} ${currency}`;
        }
    }

    formatNumber(value) {
        return new Intl.NumberFormat("fr-FR", {
            maximumFractionDigits: 2,
        }).format(Number(value) || 0);
    }

    formatCompact(value) {
        const number = Number(value) || 0;
        if (Math.abs(number) >= 1000000) {
            return `${(number / 1000000).toFixed(1).replace(".", ",")} M`;
        }
        if (Math.abs(number) >= 1000) {
            return `${(number / 1000).toFixed(0)} k`;
        }
        return this.formatNumber(number);
    }

    formatPercent(value) {
        return `${(Number(value) || 0).toFixed(1).replace(".", ",")} %`;
    }

    formatDelta(value) {
        const number = Number(value) || 0;
        const sign = number > 0 ? "+" : "";
        return `${sign}${number.toFixed(1).replace(".", ",")} %`;
    }

    formatDate(value) {
        if (!value) {
            return "—";
        }
        const datePart = String(value).slice(0, 10);
        const [year, month, day] = datePart.split("-");
        if (!year || !month || !day) {
            return value;
        }
        return `${day}/${month}/${year}`;
    }

    formatDateTime(value) {
        if (!value) {
            return "—";
        }
        const date = this.formatDate(value);
        const time = String(value).slice(11, 16);
        return time ? `${date} ${time}` : date;
    }
}

registry.category("actions").add("atlas_dashboard.dashboard", AtlasDashboard);
