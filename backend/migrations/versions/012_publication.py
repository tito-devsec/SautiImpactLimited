"""Reviewed network-level disclosure and bounded retention."""

from alembic import op
from sqlalchemy import text

revision = "012"
down_revision = "011"


def upgrade():
    op.execute("""
    CREATE TABLE impact_release (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), quarter date UNIQUE NOT NULL,
      pads_band integer NOT NULL CHECK(pads_band>=100 AND pads_band%100=0),
      created timestamptz NOT NULL DEFAULT now(),
      creator uuid NOT NULL REFERENCES staff,
      reviewer uuid REFERENCES staff CHECK(reviewer<>creator),
      published timestamptz, CHECK((published IS NULL)=(reviewer IS NULL)));
    CREATE FUNCTION public.sauti_retention() RETURNS void LANGUAGE sql SECURITY DEFINER
    SET search_path=pg_catalog,public AS $$
      DELETE FROM public.kiosk_pass WHERE expires<now();
      DELETE FROM public.staff_session WHERE expires<now();
      DELETE FROM public.login_attempt WHERE window_start<now()-interval '1 day';
      DELETE FROM public.staff_invite WHERE expires<now()-interval '30 days';
      DELETE FROM public.suggestion WHERE week<current_date-interval '90 days' AND stage='resolved';
      UPDATE public.sms_contact SET phone_cipher=NULL,state='revoked',changed=now()
        WHERE expiry<current_date-interval '30 days' AND phone_cipher IS NOT NULL;
    $$;
    REVOKE ALL ON FUNCTION public.sauti_retention() FROM PUBLIC;
    """)
    if op.get_bind().execute(text("SELECT 1 FROM pg_roles WHERE rolname='sauti_runtime'")).scalar():
        op.execute(
            "GRANT SELECT,INSERT,UPDATE ON impact_release TO sauti_runtime; GRANT EXECUTE ON FUNCTION public.sauti_retention() TO sauti_runtime"
        )


def downgrade():
    op.execute("DROP FUNCTION public.sauti_retention(); DROP TABLE impact_release")
