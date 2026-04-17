-- ============================================================
-- SEED: Create a demo organization and register demo user
-- Run this in the Supabase SQL Editor AFTER running COMPLETE_SCHEMA.sql
--
-- Step 1: Run this entire block
-- Step 2: Copy the returned org_id and user_id
-- Step 3: Paste them into frontend/.env.local
-- ============================================================

-- Create organization (returns an id you can use immediately without auth)
DO $$
DECLARE
  v_org_id uuid;
  v_user_id uuid;
BEGIN
  -- Insert the organization
  INSERT INTO organizations (name)
  VALUES ('Demo School')
  RETURNING id INTO v_org_id;

  RAISE NOTICE 'ORG_ID: %', v_org_id;

  -- We cannot insert into users without a real auth.users row.
  -- The user row will be created automatically when you sign up
  -- via Supabase Auth. Print a reminder:
  RAISE NOTICE 'Now sign up at /auth/signup in the app to create your user.';
  RAISE NOTICE 'Then run the LINK query below with your auth user id.';
END;
$$;

-- ============================================================
-- After signing up via the app, run THIS query to link your
-- auth user to the organization. Replace the UUIDs below.
--
-- INSERT INTO users (id, organization_id, role)
-- VALUES (
--   'YOUR-AUTH-USER-UUID-HERE',       -- from Supabase → Auth → Users
--   'YOUR-ORG-UUID-HERE',             -- from the NOTICE output above
--   'admin'
-- )
-- ON CONFLICT (id) DO UPDATE SET organization_id = excluded.organization_id, role = excluded.role;
-- ============================================================

-- Quick check to see all orgs created so far
SELECT id, name, created_at FROM organizations ORDER BY created_at DESC LIMIT 5;
