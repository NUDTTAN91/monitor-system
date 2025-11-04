// 主题管理
class ThemeManager {
    constructor() {
        this.currentTheme = localStorage.getItem('theme') || 'light';
        this.init();
    }
    
    init() {
        this.applyTheme(this.currentTheme);
        this.setupToggleButton();
    }
    
    applyTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        this.currentTheme = theme;
        localStorage.setItem('theme', theme);
        this.updateIcon();
    }
    
    toggle() {
        const newTheme = this.currentTheme === 'light' ? 'dark' : 'light';
        this.applyTheme(newTheme);
    }
    
    updateIcon() {
        const icon = document.getElementById('theme-icon');
        if (icon) {
            icon.className = this.currentTheme === 'light' ? 'bi bi-moon-stars-fill' : 'bi bi-sun-fill';
        }
    }
    
    setupToggleButton() {
        const toggleBtn = document.getElementById('theme-toggle');
        if (toggleBtn) {
            toggleBtn.addEventListener('click', () => this.toggle());
        }
    }
}

// 初始化主题管理器
const themeManager = new ThemeManager();

// API请求工具
class API {
    static async request(url, options = {}) {
        try {
            const response = await fetch(url, {
                ...options,
                headers: {
                    'Content-Type': 'application/json',
                    ...options.headers
                }
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            return await response.json();
        } catch (error) {
            console.error('API请求失败:', error);
            throw error;
        }
    }
    
    static get(url) {
        return this.request(url);
    }
    
    static post(url, data) {
        return this.request(url, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }
    
    static delete(url) {
        return this.request(url, {
            method: 'DELETE'
        });
    }
    
    static put(url, data) {
        return this.request(url, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }
}

// 数据刷新管理器
class DataRefresher {
    constructor(callback, interval = 3000) {
        this.callback = callback;
        this.interval = interval;
        this.timer = null;
    }
    
    start() {
        this.stop();
        this.callback();  // 立即执行一次
        this.timer = setInterval(() => this.callback(), this.interval);
    }
    
    stop() {
        if (this.timer) {
            clearInterval(this.timer);
            this.timer = null;
        }
    }
}

// 工具函数
const Utils = {
    // 格式化时间
    formatTime(timestamp) {
        if (!timestamp) return '-';
        
        // 处理SQLite返回的时间格式 "2025-11-01 11:15:27"
        // SQLite的CURRENT_TIMESTAMP返回的是UTC时间，需要转换
        let date;
        if (typeof timestamp === 'string') {
            // 如果是 "YYYY-MM-DD HH:MM:SS" 格式，添加UTC标记
            if (timestamp.match(/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/)) {
                date = new Date(timestamp + ' UTC');
            } else {
                date = new Date(timestamp);
            }
        } else {
            date = new Date(timestamp);
        }
        
        const now = new Date();
        const diff = Math.floor((now - date) / 1000);  // 秒
        
        if (diff < 0) return '刚刚';  // 防止未来时间
        if (diff < 60) return `${diff}秒前`;
        if (diff < 3600) return `${Math.floor(diff / 60)}分钟前`;
        if (diff < 86400) return `${Math.floor(diff / 3600)}小时前`;
        return `${Math.floor(diff / 86400)}天前`;
    },
    
    // 格式化完整日期时间（精确到秒）
    formatDateTime(timestamp) {
        if (!timestamp) return '-';
        
        let date;
        if (typeof timestamp === 'string') {
            // 如果是 "YYYY-MM-DD HH:MM:SS" 格式，添加UTC标记
            if (timestamp.match(/^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$/)) {
                date = new Date(timestamp + ' UTC');
            } else {
                date = new Date(timestamp);
            }
        } else {
            date = new Date(timestamp);
        }
        
        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, '0');
        const day = String(date.getDate()).padStart(2, '0');
        const hours = String(date.getHours()).padStart(2, '0');
        const minutes = String(date.getMinutes()).padStart(2, '0');
        const seconds = String(date.getSeconds()).padStart(2, '0');
        
        return `${year}-${month}-${day} ${hours}:${minutes}:${seconds}`;
    },
    
    // 格式化字节
    formatBytes(bytes, decimals = 2) {
        if (bytes === 0) return '0 B';
        
        const k = 1024;
        const dm = decimals < 0 ? 0 : decimals;
        const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
        
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        
        return parseFloat((bytes / Math.pow(k, i)).toFixed(dm)) + ' ' + sizes[i];
    },
    
    // 获取使用率颜色
    getUsageColor(usage) {
        if (usage < 60) return 'success';
        if (usage < 80) return 'warning';
        return 'danger';
    },
    
    // 显示通知
    showNotification(message, type = 'info') {
        // 简单的通知实现
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show position-fixed top-0 start-50 translate-middle-x mt-3`;
        alertDiv.style.zIndex = '9999';
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        document.body.appendChild(alertDiv);
        
        setTimeout(() => {
            alertDiv.remove();
        }, 3000);
    }
};

// ECharts 主题配置
const chartTheme = {
    getGaugeOption(title, value, max = 100) {
        const theme = themeManager.currentTheme;
        const textColor = theme === 'dark' ? '#e2e8f0' : '#212529';
        
        return {
            title: {
                text: title,
                left: 'center',
                textStyle: {
                    color: textColor
                }
            },
            series: [{
                type: 'gauge',
                min: 0,
                max: max,
                splitNumber: 10,
                radius: '80%',
                axisLine: {
                    lineStyle: {
                        width: 20,
                        color: [
                            [0.6, '#10b981'],
                            [0.8, '#f59e0b'],
                            [1, '#ef4444']
                        ]
                    }
                },
                pointer: {
                    itemStyle: {
                        color: 'auto'
                    }
                },
                axisTick: {
                    distance: -20,
                    length: 5,
                    lineStyle: {
                        color: '#fff',
                        width: 2
                    }
                },
                splitLine: {
                    distance: -20,
                    length: 20,
                    lineStyle: {
                        color: '#fff',
                        width: 4
                    }
                },
                axisLabel: {
                    color: 'auto',
                    distance: 25,
                    fontSize: 12
                },
                detail: {
                    valueAnimation: true,
                    formatter: '{value}%',
                    color: 'auto',
                    fontSize: 24,
                    offsetCenter: [0, '70%']
                },
                data: [{
                    value: value,
                    name: ''
                }]
            }]
        };
    },
    
    getLineOption(title, xData, series) {
        const theme = themeManager.currentTheme;
        const textColor = theme === 'dark' ? '#e2e8f0' : '#212529';
        const gridColor = theme === 'dark' ? '#2d3748' : '#dee2e6';
        
        return {
            title: {
                text: title,
                left: 'center',
                textStyle: {
                    color: textColor
                }
            },
            tooltip: {
                trigger: 'axis'
            },
            legend: {
                top: 30,
                textStyle: {
                    color: textColor
                }
            },
            grid: {
                left: '3%',
                right: '4%',
                bottom: '3%',
                containLabel: true
            },
            xAxis: {
                type: 'category',
                boundaryGap: false,
                data: xData,
                axisLabel: {
                    color: textColor
                },
                axisLine: {
                    lineStyle: {
                        color: gridColor
                    }
                }
            },
            yAxis: {
                type: 'value',
                axisLabel: {
                    color: textColor,
                    formatter: '{value}%'
                },
                axisLine: {
                    lineStyle: {
                        color: gridColor
                    }
                },
                splitLine: {
                    lineStyle: {
                        color: gridColor
                    }
                }
            },
            series: series
        };
    }
};
