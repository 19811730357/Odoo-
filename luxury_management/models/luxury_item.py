from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

DETAIL_FIELDS = {
    'name',
    'serial_number',
    'category',
    'condition',
    'description',
    'item_photo',
    'serial_photo',
    'purchase_proof',
}

EDITABLE_STATES = {
    'pending',
    'rejected',
}

CLERK = 'luxury_management.group_clerk'

INSPECTOR = 'luxury_management.group_inspector'

PROOF_GROUPS = f'{CLERK},{INSPECTOR}'

ALLOWED_TRANSITIONS = {
    'pending': {'inspecting'},
    'inspecting': {'approved', 'rejected'},
    'rejected': {'inspecting'},
    'approved': set(),
}


class LuxuryItem(models.Model):
    _name = 'luxury.item'
    _description = '奢侈品实物档案'

    archive_no = fields.Char(
        string='档案编号',
        readonly=True,
        copy=False,
    )

    _archive_no_unique = models.Constraint(
        'UNIQUE(archive_no)',
        '档案编号不能重复，请检查编号规则。',
    )

    name = fields.Char(
        string='商品名称',
        required=True,
    )

    serial_number = fields.Char(
        string='商品序列号',
        required=True,
    )

    category = fields.Selection(
        selection=[
            ('watch', '腕表'),
            ('bag', '箱包'),
            ('jewelry', '珠宝'),
            ('other', '其他'),
        ],
        string='商品类别',
        required=True,
    )

    description = fields.Text(
        string='商品描述',
    )

    state = fields.Selection(
        selection=[
            ('pending', '待鉴定'),
            ('inspecting', '鉴定中'),
            ('approved', '鉴定通过'),
            ('rejected', '鉴定驳回'),
        ],
        string='鉴定状态',
        default='pending',
        copy=False,
        readonly=True,
        required=True,
    )

    condition = fields.Selection(
        selection=[
            ('new', '全新'),
            ('like_new', '近乎全新'),
            ('used', '二手'),
            ('damaged', '损坏'),
        ],
        string='商品状况',
        default='new',
        required=True,
    )

    inspection_note = fields.Text(
        string='鉴定意见',
        copy=False,
    )
    
    inspector_id = fields.Many2one(
        'res.users',
        string='鉴定人',
        readonly=True,
        copy=False,
        ondelete='restrict',
    )
    
    inspected_at = fields.Datetime(
        string='鉴定完成时间',
        readonly=True,
        copy=False,
    )

    history_ids = fields.One2many(
        'luxury.inspection.history',
        'item_id',
        string='鉴定历史',
        readonly=True,
        copy=False,
    )

    item_photo = fields.Image(
        string='商品主图',
        max_width=1600,
        max_height=1600,
        copy=False,
    )

    serial_photo = fields.Image(
        string='序列号照片',
        max_width=2048,
        max_height=2048,
        groups=PROOF_GROUPS,
        copy=False,
    )

    purchase_proof = fields.Binary(
        string='购买凭证',
        attachment=True,
        groups=PROOF_GROUPS,
        copy=False,
    )

    can_edit_media = fields.Boolean(
        compute='_compute_can_edit_media',
    )

    @api.depends('state')
    @api.depends_context('uid')
    def _compute_can_edit_media(self):

        is_clerk = self.env.user.has_group(CLERK)

        for item in self:
            item.can_edit_media = (
                is_clerk
                and item.state in EDITABLE_STATES
            )



    def write(self, vals):

        self.check_access('write')

        changed = set(vals)

        if changed - DETAIL_FIELDS - {'inspection_note'}:
            raise AccessError(
                '鉴定状态及受保护字段不可直接修改'
            )

        if changed & DETAIL_FIELDS:

            if not self.env.user.has_group(CLERK):
                raise AccessError(
                    '只有商品录入员可以修改商品资料'
                )

            for item in self:
                if item.state not in EDITABLE_STATES:
                    raise UserError(
                        '仅待鉴定或已驳回的商品可以修改资料'
                    )

        if 'inspection_note' in changed:

            if not self.env.user.has_group(INSPECTOR):
                raise AccessError(
                    '只有鉴定师可以填写鉴定意见'
                )

            for item in self:
                if item.state != 'inspecting':
                    raise UserError(
                        '只能在鉴定过程中填写意见'
                    )

        return super().write(vals)

    def _prepare_create_values(self, vals_list):

        values = super()._prepare_create_values(vals_list)

        if not self.env.user.has_group(CLERK):
            raise AccessError(
                '只有商品录入员可以创建档案'
            )

        for vals in values:

            if vals.get('archive_no'):
                raise AccessError(
                    '档案编号由系统自动生成，不能手动指定。'
                )
            
            if (
                vals.get('state') != 'pending'
                or vals.get('inspection_note')
                or vals.get('inspector_id')
                or vals.get('inspected_at')
            ):
                raise AccessError(
                    '新商品必须从待鉴定开始，不能预填鉴定结果'
                )

        for vals in values:

            number = self.env['ir.sequence'].next_by_code(
                'luxury.item.archive'
            )

            if not number:
                raise UserError(
                        '找不到档案编号规则，请检查序列配置并升级模块。'
                )

            vals['archive_no'] = number

        return values

    def _transition(self, target):

        self.ensure_one()

        if not self.env.user.has_group(INSPECTOR):
            raise AccessError(
                '只有鉴定师可以修改鉴定状态'
            )

        self.check_access('write')

        current_state = self.state

        if target not in ALLOWED_TRANSITIONS[current_state]:
            raise UserError(
                '当前状态不允许执行此操作'
            )

        note = (self.inspection_note or '').strip()

        if target == 'inspecting':
            note = False

        elif not note:
            raise UserError(
                '请先填写鉴定意见'
            )

        finished = target in ('approved', 'rejected')

        super().write({
            'state': target,
            'inspection_note': note,
            'inspector_id': self.env.user.id if finished else False,
            'inspected_at': fields.Datetime.now() if finished else False,
        })

        if finished:
            self.env['luxury.inspection.history'].sudo().create({
                'item_id': self.id,
                'inspector_id': self.inspector_id.id,
                'inspected_at': self.inspected_at,
                'result': target,
                'note': note,
            })

        return True

    def action_start(self):
        return self._transition('inspecting')

    def action_approve(self):
        return self._transition('approved')

    def action_reject(self):
        return self._transition('rejected')

    
