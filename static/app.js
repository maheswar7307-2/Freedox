/* ═══════════════════════════════════════════════════════════════════════
   EduTrack — Academic Result Management System
   Frontend Logic (Sidebar, Drawer, Modals)
   ═══════════════════════════════════════════════════════════════════════ */

document.addEventListener('DOMContentLoaded', () => {
  // ── Sidebar & Drawer Logic ──
  const toggleBtn = document.getElementById('menuToggle');
  const overlay = document.getElementById('drawerOverlay');
  
  if (toggleBtn) {
    toggleBtn.addEventListener('click', () => {
      if (window.innerWidth <= 768) {
        // Mobile Drawer Toggle
        document.body.classList.toggle('drawer-open');
      } else {
        // Desktop Sidebar Collapse
        document.body.classList.toggle('sidebar-collapsed');
        // Save preference (optional, for real ERPs)
        localStorage.setItem('edutrack-sidebar-collapsed', document.body.classList.contains('sidebar-collapsed'));
      }
    });
  }

  // Restore desktop sidebar preference
  if (window.innerWidth > 768 && localStorage.getItem('edutrack-sidebar-collapsed') === 'true') {
    document.body.classList.add('sidebar-collapsed');
  }

  // Close Drawer on Overlay Click
  if (overlay) {
    overlay.addEventListener('click', () => {
      document.body.classList.remove('drawer-open');
    });
  }

  // Close Drawer when resizing past mobile breakpoint
  window.addEventListener('resize', () => {
    if (window.innerWidth > 768) {
      document.body.classList.remove('drawer-open');
    }
  });
});

// ── Toast Notifications ──
function showToast(message, type = 'info', duration = 3500) {
  // Create container if missing
  let container = document.getElementById('toastContainer');
  if (!container) {
    container = document.createElement('div');
    container.id = 'toastContainer';
    container.className = 'toast-container';
    document.body.appendChild(container);
    
    // Quick inline style for toast container if not in CSS
    container.style.position = 'fixed';
    container.style.bottom = '24px';
    container.style.right = '24px';
    container.style.display = 'flex';
    container.style.flexDirection = 'column';
    container.style.gap = '12px';
    container.style.zIndex = '9999';
  }

  const toast = document.createElement('div');
  toast.style.padding = '12px 16px';
  toast.style.background = type === 'error' ? '#fef2f2' : (type === 'success' ? '#f0fdf4' : '#ffffff');
  toast.style.color = type === 'error' ? '#991b1b' : (type === 'success' ? '#166534' : '#1e293b');
  toast.style.border = '1px solid';
  toast.style.borderColor = type === 'error' ? '#fecaca' : (type === 'success' ? '#bbf7d0' : '#e2e8f0');
  toast.style.borderRadius = '6px';
  toast.style.boxShadow = '0 4px 6px -1px rgba(0, 0, 0, 0.1)';
  toast.style.fontSize = '0.9rem';
  toast.style.fontWeight = '500';
  toast.style.minWidth = '250px';

  toast.innerHTML = `<span>${message}</span>`;
  container.appendChild(toast);

  setTimeout(() => {
    toast.style.opacity = '0';
    toast.style.transition = 'opacity 0.3s ease';
    setTimeout(() => toast.remove(), 300);
  }, duration);
}
