$(document).ready(function() {
    // 添加学生
    $('#add-student-form').on('submit', function(event) {
        event.preventDefault();
        $.ajax({
            url: '/add_student',
            method: 'POST',
            data: $(this).serialize(),
            success: function(response) {
                if (response.status === 'success') {
                    window.location.href = '/';
                } else {
                    alert('添加失败，请重试');
                }
            },
            error: function() {
                alert('网络错误，请稍后再试');
            }
        });
    });

    // 删除学生
    $(document).on('click', '.delete-student', function() {
        var row = $(this).closest('tr');
        var id = row.data('id');
        if (confirm('确定要删除该学生吗？')) {
            $.ajax({
                url: '/delete/' + id,
                method: 'DELETE',
                success: function(response) {
                    if (response.status === 'success') {
                        row.fadeOut();
                    } else {
                        alert('删除失败，请重试');
                    }
                },
                error: function() {
                    alert('网络错误，请稍后再试');
                }
            });
        }
    });

    // 编辑学生
    $('#edit-student-form').on('submit', function(event) {
        event.preventDefault();
        var id = $('[name="id"]').val();
        $.ajax({
            url: '/edit/' + id,
            method: 'POST',
            data: $(this).serialize(),
            success: function(response) {
                if (response.status === 'success') {
                    window.location.href = '/';
                } else {
                    alert('更新失败，请重试');
                }
            },
            error: function() {
                alert('网络错误，请稍后再试');
            }
        });
    });

    // 重新加载学生列表（用于在添加或编辑后立即显示变化）
    function reloadStudentList() {
        $.ajax({
            url: '/',
            method: 'GET',
            dataType: 'html',
            success: function(data) {
                $('#student-list-container').html($(data).find('#student-list').html());
            },
            error: function() {
                alert('网络错误，请稍后再试');
            }
        });
    }

    // 绑定事件到添加成功后的回调中
    $(document).on('submit', '#add-student-form', function() {
        reloadStudentList();
    });

    // 绑定事件到编辑成功后的回调中
    $(document).on('submit', '#edit-student-form', function() {
        reloadStudentList();
    });
});

// 通用工具函数
const App = {
    // 显示通知消息
    showAlert: function(message, type = 'info') {
        const alertDiv = document.createElement('div');
        alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
        alertDiv.role = 'alert';
        alertDiv.innerHTML = `
            ${message}
            <button type="button" class="close" data-dismiss="alert" aria-label="Close">
                <span aria-hidden="true">&times;</span>
            </button>
        `;
        
        document.body.prepend(alertDiv);
        
        // 3秒后自动关闭
        setTimeout(() => {
            $(alertDiv).alert('close');
        }, 3000);
    },
    
    // 检查登录状态
    checkLogin: function() {
        return new Promise((resolve, reject) => {
            fetch('/api/user/check-login', {
                method: 'GET',
                headers: {
                    'Authorization': 'Bearer ' + localStorage.getItem('token')
                }
            })
            .then(res => {
                if (res.status === 401) {
                    // 未登录，跳转到登录页
                    window.location.href = '/login';
                    reject(new Error('未登录'));
                } else {
                    return res.json();
                }
            })
            .then(data => {
                if (data.status === 'success') {
                    resolve(data.user_info);
                } else {
                    reject(new Error(data.msg));
                }
            })
            .catch(err => reject(err));
        });
    },
    
    // 加载中提示
    showLoading: function() {
        const loadingDiv = document.createElement('div');
        loadingDiv.id = 'app-loading';
        loadingDiv.className = 'd-flex justify-content-center align-items-center fixed-top w-100 h-100 bg-white bg-opacity-75 z-3';
        loadingDiv.innerHTML = `
            <div class="spinner-border text-primary" role="status">
                <span class="sr-only">Loading...</span>
            </div>
        `;
        document.body.appendChild(loadingDiv);
    },
    
    // 隐藏加载中提示
    hideLoading: function() {
        const loadingDiv = document.getElementById('app-loading');
        if (loadingDiv) {
            document.body.removeChild(loadingDiv);
        }
    }
};

// DOM加载完成后执行
document.addEventListener('DOMContentLoaded', function() {
    // 为所有带有data-confirm的按钮添加确认提示
    document.querySelectorAll('[data-confirm]').forEach(button => {
        button.addEventListener('click', function(e) {
            const message = this.getAttribute('data-confirm') || '确定要执行此操作吗？';
            if (!confirm(message)) {
                e.preventDefault();
                e.stopPropagation();
            }
        });
    });
});