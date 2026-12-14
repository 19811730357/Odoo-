import { Component, onWillStart, proxy, useProps } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { deserializeDateTime, formatDateTime } from "@web/core/l10n/dates";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

const ITEM_ACTION = "luxury_management.luxury_item_action";
const STATES = {
    pending: "待鉴定",
    inspecting: "鉴定中",
    approved: "鉴定通过",
    rejected: "鉴定驳回",
};
const CATEGORIES = { watch: "腕表", bag: "箱包", jewelry: "珠宝", other: "其他" };

// 每件商品只属于一个“当前状态 × 商品类别”组合，复鉴记录不参与商品计数。
function summarize(groups) {
    const byState = {};
    const byCategory = {};
    let total = 0;
    for (const { state, category, __count: count } of groups) {
        total += count;
        byState[state] = (byState[state] || 0) + count;
        byCategory[category] = (byCategory[category] || 0) + count;
    }
    const approved = byState.approved || 0;
    const rejected = byState.rejected || 0;
    const finished = approved + rejected;
    const rate = finished ? 100 * approved / finished : null;
    const cards = [{ key: "all", label: "全部商品", count: total }];
    for (const [key, label] of Object.entries(STATES)) {
        cards.push({ key, label, count: byState[key] || 0 });
    }
    const categories = Object.entries(CATEGORIES).map(([key, label]) => {
        const count = byCategory[key] || 0;
        return { key, label, count, percent: total ? 100 * count / total : 0 };
    });
    categories.sort((a, b) => b.count - a.count);
    return { cards, categories, approved, rejected, finished, rate, total };
}

export class InspectionDashboard extends Component {
    static template = "luxury_management.InspectionDashboard";
    props = useProps(standardActionServiceProps);

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = proxy({ loading: false, error: false, data: null });
        onWillStart(() => this.refresh());
    }

    async refresh() {
        if (this.state.loading) {
            return;
        }
        this.state.loading = true;
        this.state.error = false;
        try {
            const [groups, history] = await Promise.all([
                this.orm.formattedReadGroup("luxury.item", [], ["state", "category"], ["__count"]),
                this.orm.searchRead("luxury.inspection.history", [],
                    ["item_id", "inspector_id", "inspected_at", "result"],
                    { order: "inspected_at desc, id desc", limit: 5 }),
            ]);
            this.state.data = {
                ...summarize(groups),
                recent: history.map((row) => ({
                    id: row.id,
                    itemId: row.item_id[0],
                    name: row.item_id[1],
                    inspector: row.inspector_id[1],
                    time: formatDateTime(deserializeDateTime(row.inspected_at), { format: "yyyy-MM-dd HH:mm" }),
                    result: row.result,
                    label: STATES[row.result],
                })),
                updated: new Date().toLocaleTimeString("zh-CN", { hour12: false }),
            };
        } catch (error) {
            this.state.error = true;
            this.state.data = null;
            console.error("Failed to load inspection dashboard", error);
        } finally {
            this.state.loading = false;
        }
    }

    percent(value) {
        return value === null ? "—" : Number(value.toFixed(1)) + "%";
    }

    openItems(filter, viewType = "list") {
        const additionalContext = filter ? { ["search_default_" + filter]: 1 } : {};
        return this.action.doAction(ITEM_ACTION, { additionalContext, viewType });
    }

    openItem(itemId) {
        return this.action.doAction({
            name: "商品档案", type: "ir.actions.act_window",
            res_model: "luxury.item", res_id: itemId, views: [[false, "form"]],
        });
    }
}

registry.category("actions").add("luxury_management.dashboard", InspectionDashboard);

