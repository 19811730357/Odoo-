{
    'name': '奢侈品鉴定管理系统',
    'version': '20.0.1.1.0',
    'category': 'Sales',
    'summary': '奢侈品档案管理、鉴定审批与数据统计',
    'author': 'PHY_TECH',
    'license': 'LGPL-3',
    'depends': ['base', 'web'],
    'data': [
        'security/luxury_management_security.xml',
        'security/ir.access.csv',
        'data/ir_sequence_data.xml',
        'views/luxury_item_analysis.xml',
        'views/luxury_item_views.xml',
        'views/menus.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'luxury_management/static/src/dashboard/dashboard.js',
            'luxury_management/static/src/dashboard/dashboard.xml',
            'luxury_management/static/src/dashboard/dashboard.scss',
        ],
    },
    'installable': True,
    'application': True,
}
