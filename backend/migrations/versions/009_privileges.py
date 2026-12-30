"""Limit the runtime account on deployments provisioned with ops/init-db.sh."""

from alembic import op
from sqlalchemy import text

revision = "009"
down_revision = "008"


def provisioned():
    return (
        op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar()
    )


def upgrade():
    if not provisioned():
        return
    op.execute("""
    GRANT SELECT,INSERT ON audit,movement,day_close,command,assessment,receipt,invitation TO sauti_runtime;
    GRANT SELECT,INSERT,UPDATE ON organization,need,pledge,lesson,suggestion,subscription,sms_slot TO sauti_runtime;
    GRANT SELECT,INSERT,UPDATE,DELETE ON membership,staff_session,login_attempt,kiosk_pass TO sauti_runtime;
    GRANT SELECT,UPDATE(active,last_step) ON staff TO sauti_runtime;
    GRANT USAGE ON ALL SEQUENCES IN SCHEMA public TO sauti_runtime;
    """)


def downgrade():
    if provisioned():
        op.execute("""
        REVOKE ALL ON audit,movement,day_close,command,assessment,receipt,invitation,organization,
            need,pledge,lesson,suggestion,subscription,sms_slot,membership,staff_session,login_attempt,kiosk_pass,staff FROM sauti_runtime;
        REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM sauti_runtime;
        """)
