# FILMLAB Portainer Docker Build Error - Fix Guide

## Problem: `lstat /data/compose/*/docker: no such file or directory`

**Error Message:**
```
Failed to deploy a stack: Service spektrafilm Building resolve : lstat /data/compose/116/docker: no such file or directory
```

This error occurs when deploying FILMLAB via Portainer and means Docker can't find the Dockerfile during the build process.

---

## Root Cause

The original `docker-compose.yml` had Dockerfile paths that weren't explicitly relative to the build context:

```yaml
# ❌ WRONG
spektrafilm:
  build:
    context: .
    dockerfile: docker/Dockerfile.renderer  # Missing ./
```

When Portainer mounts the compose files at internal paths like `/data/compose/116/`, the relative path `docker/Dockerfile.renderer` doesn't resolve correctly because Docker looks for `/data/compose/116/docker/Dockerfile.renderer` without the leading `./`.

---

## Solution

Update your `docker-compose.yml` to use explicit relative paths:

```yaml
# ✅ CORRECT
spektrafilm:
  build:
    context: .
    dockerfile: ./docker/Dockerfile.renderer  # With ./

gui:
  build:
    context: .
    dockerfile: ./docker/Dockerfile.gui      # With ./
```

The `./` prefix explicitly tells Docker to look relative to the build context (`.`), and this works correctly both locally and in Portainer.

---

## Steps to Fix

### 1. Update Local `docker-compose.yml`
Ensure both services have the corrected Dockerfile paths:

```yaml
services:
  gui:
    build:
      context: .
      dockerfile: ./docker/Dockerfile.gui    # <- Added ./
    # ... rest of config

  spektrafilm:
    build:
      context: .
      dockerfile: ./docker/Dockerfile.renderer  # <- Added ./
    # ... rest of config
```

### 2. In Portainer (If Already Deployed)

**Option A: Edit & Redeploy**
1. Go to **Stacks** → `filmlab`
2. Click **Editor** tab
3. Find the `build:` sections for both `gui` and `spektrafilm`
4. Update `dockerfile:` lines:
   - Change `dockerfile: docker/Dockerfile.gui` → `dockerfile: ./docker/Dockerfile.gui`
   - Change `dockerfile: docker/Dockerfile.renderer` → `dockerfile: ./docker/Dockerfile.renderer`
5. Click **Update the stack**
6. Wait for rebuild and restart

**Option B: Delete & Redeploy Fresh**
1. Go to **Stacks** → `filmlab`
2. Click **Delete** (choose "Remove volumes" option based on your needs)
3. Create **+ Add Stack** (copy from [PORTAINER_QUICK.md](PORTAINER_QUICK.md))
4. Use the corrected compose file from this repo

---

## Verification

After applying the fix, verify it works:

### Local Test
```bash
cd /path/to/spektrafilm
docker-compose config --services
# Should output: gui, spektrafilm (no errors)

docker-compose build --no-cache
# Should build successfully
```

### In Portainer
1. Go to **Stacks** → `filmlab` → **Logs**
2. Build should complete with no path-related errors
3. Services should start and show as "Running"

---

## Why This Fix Works

1. **Explicit Path:** `./docker/Dockerfile.gui` is unambiguous — it means "docker directory relative to current context"
2. **Portainer Compatible:** Works regardless of where Portainer mounts the compose files
3. **Local Compatibility:** Also works fine when running locally with `docker-compose`
4. **Docker Standard:** This is the recommended way to specify dockerfile paths

---

## Additional Notes

- The leading `./` is not strictly required by Docker on many systems, but Portainer's file mounting behavior makes it necessary
- This fix is now included in the main `docker-compose.yml`
- Future updates to Portainer or Docker may require similar small adjustments

---

## Need Help?

If you still see errors after applying this fix:

1. **Check Portainer logs:** Stack → filmlab → Logs (view recent entries)
2. **Verify repo sync:** Make sure you pulled the latest `docker-compose.yml`
3. **Clear build cache:** Delete stack completely, rebuild fresh
4. **Check file permissions:** Ensure `docker/` subdirectory and files are readable

For detailed troubleshooting, see [PORTAINER_SETUP.md](PORTAINER_SETUP.md) troubleshooting section.
