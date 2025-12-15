/**
 * Welcome页面JavaScript
 * 处理关闭按钮功能
 */

// 关闭按钮功能
document.addEventListener('DOMContentLoaded', function() {
    const closeBtn = document.getElementById('close-btn');
    
    if (closeBtn) {
        closeBtn.addEventListener('click', function() {
            // 尝试使用Chrome扩展API关闭标签页
            if (chrome && chrome.tabs) {
                chrome.tabs.getCurrent(function(tab) {
                    if (tab && tab.id) {
                        chrome.tabs.remove(tab.id);
                    } else {
                        // 如果无法通过API关闭，尝试其他方法
                        try {
                            window.close();
                        } catch (e) {
                            // 如果window.close()也失败，提示用户
                            alert('请手动关闭此标签页');
                        }
                    }
                });
            } else {
                // 如果不是扩展环境，尝试普通关闭方法
                try {
                    if (window.history.length > 1) {
                        window.history.back();
                    } else {
                        window.close();
                    }
                } catch (e) {
                    alert('请手动关闭此标签页');
                }
            }
        });
    }
});

