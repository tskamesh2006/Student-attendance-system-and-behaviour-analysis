document.addEventListener("DOMContentLoaded", () => {
    // 1. Mobile Sidebar Toggle
    const sidebar = document.querySelector(".sidebar");
    const mainContent = document.querySelector(".main-content");
    
    // Create mobile menu button if screen is small and button doesn't exist
    if (window.innerWidth <= 768 && sidebar) {
        const toggleBtn = document.createElement("button");
        toggleBtn.innerHTML = "&#9776;";
        toggleBtn.className = "btn btn-secondary";
        toggleBtn.style.position = "fixed";
        toggleBtn.style.bottom = "20px";
        toggleBtn.style.right = "20px";
        toggleBtn.style.zIndex = "300";
        toggleBtn.style.borderRadius = "50%";
        toggleBtn.style.width = "50px";
        toggleBtn.style.height = "50px";
        toggleBtn.style.fontSize = "1.5rem";
        toggleBtn.style.display = "flex";
        toggleBtn.style.alignItems = "center";
        toggleBtn.style.justifyContent = "center";
        toggleBtn.style.boxShadow = "0 4px 20px rgba(0,0,0,0.5)";
        
        document.body.appendChild(toggleBtn);
        
        toggleBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            sidebar.classList.toggle("active");
        });
        
        document.addEventListener("click", (e) => {
            if (sidebar.classList.contains("active") && !sidebar.contains(e.target)) {
                sidebar.classList.remove("active");
            }
        });
    }
    
    // 2. Flash Messages Auto-dismissal
    const flashMessages = document.querySelectorAll(".flash-message");
    flashMessages.forEach((msg) => {
        setTimeout(() => {
            msg.style.transition = "opacity 0.5s ease, transform 0.5s ease";
            msg.style.opacity = "0";
            msg.style.transform = "translateY(-10px)";
            setTimeout(() => {
                msg.remove();
            }, 500);
        }, 4000);
    });
});

// 3. Modal helper functions
function openModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.add("active");
        document.body.style.overflow = "hidden"; // Disable background scrolling
    }
}

function closeModal(modalId) {
    const modal = document.getElementById(modalId);
    if (modal) {
        modal.classList.remove("active");
        document.body.style.overflow = ""; // Re-enable background scrolling
    }
}
