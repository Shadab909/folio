#!/bin/bash
# Folio .deb Package Builder
# Builds a standalone .deb file using dpkg-deb

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PKG_NAME="folio"
PKG_VERSION="1.0"
BUILD_DIR="${SCRIPT_DIR}/folio-deb-build"
TARGET_DIR="${SCRIPT_DIR}/target"
DEB_FILE="${TARGET_DIR}/${PKG_NAME}_${PKG_VERSION}_all.deb"

echo "=== Building Folio .deb package ==="
echo ""

# Clean previous build
rm -rf "${BUILD_DIR}"
mkdir -p "${BUILD_DIR}"
mkdir -p "${TARGET_DIR}"

# Create directory structure
mkdir -p "${BUILD_DIR}/DEBIAN"
mkdir -p "${BUILD_DIR}/opt/folio/viewers"
mkdir -p "${BUILD_DIR}/usr/share/applications"
mkdir -p "${BUILD_DIR}/usr/share/icons/hicolor/512x512/apps"

# Copy DEBIAN control files
cp "${SCRIPT_DIR}/debian/control" "${BUILD_DIR}/DEBIAN/control"
cp "${SCRIPT_DIR}/debian/postinst" "${BUILD_DIR}/DEBIAN/postinst"
chmod 755 "${BUILD_DIR}/DEBIAN/postinst"

# Create prerm script (cleanup on uninstall)
cat > "${BUILD_DIR}/DEBIAN/prerm" << 'EOF'
#!/bin/bash
set -e
rm -rf /opt/folio/venv
rm -rf /opt/folio/__pycache__
rm -rf /opt/folio/viewers/__pycache__
rm -f /usr/share/applications/com.folio.editor.desktop
rm -f /usr/share/icons/hicolor/512x512/apps/com.folio.editor.png
if command -v gtk-update-icon-cache &> /dev/null; then
    gtk-update-icon-cache -f -t /usr/share/icons/hicolor 2>/dev/null || true
fi
EOF
chmod 755 "${BUILD_DIR}/DEBIAN/prerm"

# Copy application files
cp "${SCRIPT_DIR}/app.py" "${BUILD_DIR}/opt/folio/"
cp "${SCRIPT_DIR}/window.py" "${BUILD_DIR}/opt/folio/"
cp "${SCRIPT_DIR}/file_handler.py" "${BUILD_DIR}/opt/folio/"
cp "${SCRIPT_DIR}/style.css" "${BUILD_DIR}/opt/folio/"
cp "${SCRIPT_DIR}/run.sh" "${BUILD_DIR}/opt/folio/"
cp "${SCRIPT_DIR}/settings.py" "${BUILD_DIR}/opt/folio/"
cp "${SCRIPT_DIR}/preferences.py" "${BUILD_DIR}/opt/folio/"
chmod +x "${BUILD_DIR}/opt/folio/run.sh"

# Copy main icon to standard icon folder
cp "${SCRIPT_DIR}/assets/icons/icon-512.png" "${BUILD_DIR}/usr/share/icons/hicolor/512x512/apps/com.folio.editor.png"
# Also keep a copy for the window chrome
cp "${SCRIPT_DIR}/assets/icons/icon-512.png" "${BUILD_DIR}/opt/folio/icon-512.png"

# Copy viewers
cp "${SCRIPT_DIR}/viewers/__init__.py" "${BUILD_DIR}/opt/folio/viewers/"
cp "${SCRIPT_DIR}/viewers/txt_editor.py" "${BUILD_DIR}/opt/folio/viewers/"
cp "${SCRIPT_DIR}/viewers/pdf_viewer.py" "${BUILD_DIR}/opt/folio/viewers/"
cp "${SCRIPT_DIR}/viewers/md_viewer.py" "${BUILD_DIR}/opt/folio/viewers/"
cp "${SCRIPT_DIR}/viewers/doc_viewer.py" "${BUILD_DIR}/opt/folio/viewers/"

# Copy desktop file directly to standard applications folder
cp "${SCRIPT_DIR}/debian/com.folio.editor.desktop" "${BUILD_DIR}/usr/share/applications/com.folio.editor.desktop"

# Build the .deb
dpkg-deb --build "${BUILD_DIR}" "${DEB_FILE}"

# Cleanup
rm -rf "${BUILD_DIR}"

echo ""
echo "=== Package built successfully! ==="
echo ""
echo "  Output: ${DEB_FILE}"
echo ""
echo "  Install:   sudo dpkg -i ${DEB_FILE}"
echo "  Uninstall: sudo dpkg -r folio"
echo ""
