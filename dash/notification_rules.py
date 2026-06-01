from dash.models import NotificationRuleConfig


ROLE_TO_GROUP = {
    'student': 'students',
    'viewer': 'students',
    'instructor': 'instructors',
    'admin': 'admins',
}


def get_allowed_groups(action):
    cfg = NotificationRuleConfig.get_solo()
    rules = cfg.rules or NotificationRuleConfig.default_rules()
    return set(rules.get(action, []))


def group_for_role(role):
    return ROLE_TO_GROUP.get((role or '').lower(), '')


def is_group_allowed(action, role):
    group = group_for_role(role)
    if not group:
        return False
    return group in get_allowed_groups(action)
