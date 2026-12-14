from odoo import fields, models


class LuxuryInspectionHistory(models.Model):
    _name = 'luxury.inspection.history'
    _description = '鉴定历史'
    _rec_name = 'item_id'
    _order = 'inspected_at desc, id desc'
    _allow_sudo_commands = False

    item_id = fields.Many2one(
        'luxury.item',
        string='商品',
        required=True,
        index=True,
        ondelete='restrict',
    )

    inspector_id = fields.Many2one(
        'res.users',
        string='鉴定人',
        required=True,
        ondelete='restrict',
    )

    inspected_at = fields.Datetime(
        string='鉴定完成时间',
        required=True,
    )

    result = fields.Selection(
        selection=[
            ('approved', '鉴定通过'),
            ('rejected', '鉴定驳回'),
        ],
        string='鉴定结果',
        required=True,
    )

    note = fields.Text(
        string='鉴定意见',
        required=True,
    )
