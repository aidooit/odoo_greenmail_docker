{
    'name': 'GreenMail Demo Setup',
    'version': '1.0',
    'category': 'Tools',
    'summary': 'Demo data for GreenMail email testing',
    'description': """
        Creates demo partners and configures incoming/outgoing mail servers
        for GreenMail integration testing.
    """,
    'author': 'Demo',
    'depends': ['sale_management', 'contacts'],
    'data': [
        'data/demo_data.xml',
    ],
    'installable': True,
    'auto_install': False,
    'license': 'LGPL-3',
}
