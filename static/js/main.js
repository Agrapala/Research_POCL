// PoCL Server Web Interface JavaScript

$(document).ready(function() {
    // Initialize tooltips
    $('[data-bs-toggle="tooltip"]').tooltip();
    
    // Initialize popovers
    $('[data-bs-toggle="popover"]').popover();
    
    // Auto-refresh system info every 5 seconds
    setInterval(function() {
        updateSystemInfo();
    }, 5000);
    
    // Initialize dashboard
    initializeDashboard();
});

// Global variables
let systemInfo = {};
let refreshIntervals = {};

// Initialize dashboard components
function initializeDashboard() {
    console.log('PoCL Server Dashboard initialized');
    
    // Load initial data
    updateSystemInfo();
    
    // Set up auto-refresh for different components
    setupAutoRefresh();
}

// Set up auto-refresh intervals for different components
function setupAutoRefresh() {
    // System info - every 5 seconds
    refreshIntervals.systemInfo = setInterval(updateSystemInfo, 5000);
    
    // Node status - every 3 seconds
    refreshIntervals.nodeStatus = setInterval(updateNodeStatus, 3000);
    
    // Aggregation status - every 2 seconds
    refreshIntervals.aggregationStatus = setInterval(updateAggregationStatus, 2000);
}

// Update system information
function updateSystemInfo() {
    $.get('/api/system_info')
        .done(function(data) {
            systemInfo = data;
            updateSystemInfoDisplay(data);
        })
        .fail(function() {
            console.error('Failed to fetch system info');
        });
}

// Update system info display
function updateSystemInfoDisplay(data) {
    // Update status indicators
    updateStatusIndicator('server-status', data.server_status);
    updateStatusIndicator('aggregation-status', data.aggregation_status);
    updateStatusIndicator('distributor-status', data.distributor_status);
    
    // Update counters
    $('#active-nodes').text(data.active_nodes + '/' + data.total_nodes);
    $('#total-models').text(data.model_files ? data.model_files.length : 0);
    
    // Update timestamp
    $('#last-update').text(new Date().toLocaleTimeString());
}

// Update status indicator
function updateStatusIndicator(elementId, status) {
    const element = $('#' + elementId);
    if (element.length === 0) return;
    
    element.removeClass('text-success text-warning text-danger text-secondary');
    
    switch(status) {
        case 'running':
        case 'active':
        case 'connected':
            element.addClass('text-success');
            break;
        case 'idle':
        case 'waiting':
            element.addClass('text-warning');
            break;
        case 'stopped':
        case 'disconnected':
        case 'error':
            element.addClass('text-danger');
            break;
        default:
            element.addClass('text-secondary');
    }
    
    element.text(status.charAt(0).toUpperCase() + status.slice(1));
}

// Update node status
function updateNodeStatus() {
    $.get('/api/node_status')
        .done(function(data) {
            updateNodeStatusDisplay(data);
        })
        .fail(function() {
            console.error('Failed to fetch node status');
        });
}

// Update node status display
function updateNodeStatusDisplay(data) {
    // Update node cards
    Object.keys(data.nodes || {}).forEach(nodeId => {
        const node = data.nodes[nodeId];
        updateNodeCard(nodeId, node);
    });
}

// Update individual node card
function updateNodeCard(nodeId, node) {
    const card = $(`#node-card-${nodeId}`);
    if (card.length === 0) return;
    
    // Update status badge
    const statusBadge = card.find('.status-badge');
    statusBadge.removeClass('bg-success bg-warning bg-danger bg-secondary');
    
    switch(node.status) {
        case 'connected':
            statusBadge.addClass('bg-success');
            break;
        case 'disconnected':
            statusBadge.addClass('bg-danger');
            break;
        case 'connecting':
            statusBadge.addClass('bg-warning');
            break;
        default:
            statusBadge.addClass('bg-secondary');
    }
    
    statusBadge.text(node.status.charAt(0).toUpperCase() + node.status.slice(1));
    
    // Update last seen
    card.find('.last-seen').text(node.last_seen ? 
        new Date(node.last_seen).toLocaleString() : 'Never');
    
    // Update models count
    card.find('.models-count').text(node.models_received || 0);
}

// Update aggregation status
function updateAggregationStatus() {
    $.get('/api/aggregation_status')
        .done(function(data) {
            updateAggregationStatusDisplay(data);
        })
        .fail(function() {
            console.error('Failed to fetch aggregation status');
        });
}

// Update aggregation status display
function updateAggregationStatusDisplay(data) {
    // Update progress
    if (data.current_round && data.total_rounds) {
        const progress = (data.current_round / data.total_rounds) * 100;
        $('.progress-bar').css('width', progress + '%');
        $('.progress-text').text(Math.round(progress) + '%');
    }
    
    // Update status
    $('#aggregation-status').text(data.status || 'Idle');
    
    // Update metrics
    $('#current-round').text(data.current_round || 0);
    $('#total-rounds').text(data.total_rounds || 0);
    $('#models-aggregated').text(data.models_aggregated || 0);
    $('#global-accuracy').text((data.global_accuracy || 0).toFixed(4));
}

// Server control functions
function startServer() {
    showLoading('Starting server...');
    $.post('/api/start_server')
        .done(function(data) {
            hideLoading();
            if (data.success) {
                showAlert('success', data.message);
                updateSystemInfo();
            } else {
                showAlert('danger', data.message);
            }
        })
        .fail(function() {
            hideLoading();
            showAlert('danger', 'Failed to start server');
        });
}

function stopServer() {
    if (confirm('Are you sure you want to stop the server?')) {
        showLoading('Stopping server...');
        $.post('/api/stop_server')
            .done(function(data) {
                hideLoading();
                if (data.success) {
                    showAlert('warning', data.message);
                    updateSystemInfo();
                } else {
                    showAlert('danger', data.message);
                }
            })
            .fail(function() {
                hideLoading();
                showAlert('danger', 'Failed to stop server');
            });
    }
}

function restartServer() {
    if (confirm('Are you sure you want to restart the server?')) {
        showLoading('Restarting server...');
        $.post('/api/restart_server')
            .done(function(data) {
                hideLoading();
                if (data.success) {
                    showAlert('info', data.message);
                    setTimeout(() => {
                        location.reload();
                    }, 3000);
                } else {
                    showAlert('danger', data.message);
                }
            })
            .fail(function() {
                hideLoading();
                showAlert('danger', 'Failed to restart server');
            });
    }
}

// Aggregation control functions
function startAggregation() {
    showLoading('Starting aggregation...');
    $.post('/api/start_aggregation')
        .done(function(data) {
            hideLoading();
            if (data.success) {
                showAlert('success', data.message);
                updateAggregationStatus();
            } else {
                showAlert('danger', data.message);
            }
        })
        .fail(function() {
            hideLoading();
            showAlert('danger', 'Failed to start aggregation');
        });
}

function stopAggregation() {
    if (confirm('Are you sure you want to stop the aggregation?')) {
        showLoading('Stopping aggregation...');
        $.post('/api/stop_aggregation')
            .done(function(data) {
                hideLoading();
                if (data.success) {
                    showAlert('warning', data.message);
                    updateAggregationStatus();
                } else {
                    showAlert('danger', data.message);
                }
            })
            .fail(function() {
                hideLoading();
                showAlert('danger', 'Failed to stop aggregation');
            });
    }
}

// Distribution control functions
function startDistributor() {
    showLoading('Starting distributor...');
    $.post('/api/start_distributor')
        .done(function(data) {
            hideLoading();
            if (data.success) {
                showAlert('success', data.message);
                updateSystemInfo();
            } else {
                showAlert('danger', data.message);
            }
        })
        .fail(function() {
            hideLoading();
            showAlert('danger', 'Failed to start distributor');
        });
}

function distributeModel(modelName) {
    showLoading('Distributing model...');
    $.post('/api/distribute_model', {model: modelName})
        .done(function(data) {
            hideLoading();
            if (data.success) {
                showAlert('success', data.message);
            } else {
                showAlert('danger', data.message);
            }
        })
        .fail(function() {
            hideLoading();
            showAlert('danger', 'Failed to distribute model');
        });
}

// Node management functions
function pingNode(nodeId) {
    $.get('/api/ping_node/' + nodeId)
        .done(function(data) {
            if (data.success) {
                showAlert(data.connected ? 'success' : 'warning', data.message);
                updateNodeStatus();
            } else {
                showAlert('danger', 'Ping failed');
            }
        })
        .fail(function() {
            showAlert('danger', 'Ping failed');
        });
}

function disconnectNode(nodeId) {
    if (confirm(`Are you sure you want to disconnect ${nodeId}?`)) {
        $.post('/api/disconnect_node/' + nodeId)
            .done(function(data) {
                if (data.success) {
                    showAlert('warning', data.message);
                    updateNodeStatus();
                } else {
                    showAlert('danger', data.message);
                }
            })
            .fail(function() {
                showAlert('danger', 'Failed to disconnect node');
            });
    }
}

// Model management functions
function uploadModel() {
    $('#uploadModal').modal('show');
}

function downloadModel(filename) {
    window.open('/api/download_model/' + filename, '_blank');
}

function deleteModel(filename) {
    if (confirm(`Are you sure you want to delete ${filename}?`)) {
        $.ajax({
            url: '/api/delete_model/' + filename,
            type: 'DELETE',
            success: function(data) {
                if (data.success) {
                    showAlert('success', data.message);
                    updateSystemInfo();
                } else {
                    showAlert('danger', data.message);
                }
            }
        });
    }
}

// Utility functions
function showAlert(type, message) {
    const alertHtml = `
        <div class="alert alert-${type} alert-dismissible fade show" role="alert">
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        </div>
    `;
    $('.container-fluid').prepend(alertHtml);
    
    // Auto-dismiss after 5 seconds
    setTimeout(() => {
        $('.alert').fadeOut();
    }, 5000);
}

function showLoading(message) {
    const loadingHtml = `
        <div class="loading-overlay">
            <div class="loading-content">
                <div class="spinner-border text-primary" role="status">
                    <span class="visually-hidden">Loading...</span>
                </div>
                <div class="loading-message">${message}</div>
            </div>
        </div>
    `;
    $('body').append(loadingHtml);
}

function hideLoading() {
    $('.loading-overlay').remove();
}

function formatBytes(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function formatTimestamp(timestamp) {
    return new Date(timestamp).toLocaleString();
}

function formatDuration(seconds) {
    const hours = Math.floor(seconds / 3600);
    const minutes = Math.floor((seconds % 3600) / 60);
    const secs = seconds % 60;
    
    if (hours > 0) {
        return `${hours}h ${minutes}m ${secs}s`;
    } else if (minutes > 0) {
        return `${minutes}m ${secs}s`;
    } else {
        return `${secs}s`;
    }
}

// Export functions for global access
window.PoCL = {
    startServer,
    stopServer,
    restartServer,
    startAggregation,
    stopAggregation,
    startDistributor,
    distributeModel,
    pingNode,
    disconnectNode,
    uploadModel,
    downloadModel,
    deleteModel,
    showAlert,
    formatBytes,
    formatTimestamp,
    formatDuration
};

// CSS for loading overlay
const loadingCSS = `
    <style>
    .loading-overlay {
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background-color: rgba(0, 0, 0, 0.5);
        display: flex;
        justify-content: center;
        align-items: center;
        z-index: 9999;
    }
    
    .loading-content {
        background: white;
        padding: 2rem;
        border-radius: 0.5rem;
        text-align: center;
        box-shadow: 0 0.5rem 1rem rgba(0, 0, 0, 0.15);
    }
    
    .loading-message {
        margin-top: 1rem;
        font-weight: 500;
        color: #333;
    }
    </style>
`;

$('head').append(loadingCSS);
