set -e
sha="$1"
src=/tmp/src
out=.vercel/output

mkdir -p "$src" public
curl -fsSL "https://codeload.github.com/Raj24-dev/Growth-Strategy/tar.gz/$sha" | tar xz -C "$src" --strip-components=1
test -s "$src/api/chat.js"

mkdir -p "$out/static" "$out/functions/api/chat.func/api" "$out/functions/api/chat.func/public" "$out/functions/api/config.func/api"
cp -r "$src/public/." public/
cp -r "$src/public/." "$out/static/"
cp "$src/api/chat.js" "$out/functions/api/chat.func/api/chat.js"
cp "$src/public/model.js" "$out/functions/api/chat.func/public/model.js"
cp "$src/api/config.js" "$out/functions/api/config.func/api/config.js"

echo '{"version":3,"routes":[{"src":"/(.*)","headers":{"X-Content-Type-Options":"nosniff"},"continue":true},{"handle":"filesystem"}]}' > "$out/config.json"
echo '{"runtime":"nodejs22.x","handler":"api/chat.js","launcherType":"Nodejs","shouldAddHelpers":true,"maxDuration":60}' > "$out/functions/api/chat.func/.vc-config.json"
echo '{"runtime":"nodejs22.x","handler":"api/config.js","launcherType":"Nodejs","shouldAddHelpers":true}' > "$out/functions/api/config.func/.vc-config.json"
