// AJAX user search and sorting functionality
document.addEventListener('DOMContentLoaded', function() {
    const searchInput = document.getElementById('user-search');
    const searchResults = document.getElementById('search-results');
    const usersTableContainer = document.getElementById('users-table-container');
    const usersTbody = document.getElementById('users-tbody');
    const originalTable = usersTableContainer.innerHTML;
    const sortableHeaders = document.querySelectorAll('th.sortable');
    
    // Get URLs from data attributes
    const sortedUrl = usersTableContainer.getAttribute('data-sorted-url');
    const searchUrl = usersTableContainer.getAttribute('data-search-url');

    let searchTimeout;
    let currentSort = '-created_at';
    let currentPage = 1;
    let lastClickedColumn = null;
    let clickCount = 0;

    // Handle sortable column clicks
    sortableHeaders.forEach(header => {
        header.addEventListener('click', function() {
            const sortField = this.getAttribute('data-sort');
            
            // Track clicks for 3-way toggle
            if (sortField === lastClickedColumn) {
                clickCount++;
            } else {
                lastClickedColumn = sortField;
                clickCount = 1;
            }
            
            // 3-way toggle: ascending → descending → default
            if (clickCount === 1) {
                // First click: ascending
                currentSort = sortField;
            } else if (clickCount === 2) {
                // Second click: descending
                currentSort = '-' + sortField;
            } else {
                // Third click: back to default
                currentSort = '-created_at';
                lastClickedColumn = null;
                clickCount = 0;
            }
            
            currentPage = 1;
            
            // Update sort indicators
            updateSortIndicators(lastClickedColumn, currentSort.startsWith('-'));
            
            // Fetch sorted data
            fetchSortedUsers(currentSort, currentPage);
        });
    });

    function updateSortIndicators(activeField, descending) {
        sortableHeaders.forEach(header => {
            const indicator = header.querySelector('.sort-indicator');
            if (header.getAttribute('data-sort') === activeField) {
                indicator.textContent = descending ? ' ▼' : ' ▲';
                header.classList.add('active-sort');
            } else {
                indicator.textContent = '';
                header.classList.remove('active-sort');
            }
        });
    }

    function fetchSortedUsers(sortBy, page) {
        fetch(`${sortedUrl}?sort_by=${encodeURIComponent(sortBy)}&page=${page}`)
            .then(response => response.json())
            .then(data => {
                renderSortedTable(data);
                searchResults.innerHTML = '';
                usersTableContainer.style.display = 'block';
            })
            .catch(error => {
                console.error('Sort error:', error);
            });
    }

    function renderSortedTable(data) {
        if (data.users.length === 0) {
            usersTbody.innerHTML = `
                <tr>
                    <td colspan="6" style="text-align: center; padding: 20px;">No users found.</td>
                </tr>
            `;
            return;
        }

        const startIndex = (data.page - 1) * 20 + 1;
        const rows = data.users.map((user, index) => `
            <tr>
                <td class="row-number">${startIndex + index}</td>
                <td class="user-name">${escapeHtml(user.name)}</td>
                <td class="user-email">${escapeHtml(user.email)}</td>
                <td>
                    <span class="role-badge role-badge--${user.role.toLowerCase()}">
                        ${capitalize(user.role)}
                    </span>
                </td>
                <td>
                    <span class="status-badge status-badge--${user.verified ? 'verified' : 'pending'}">
                        ${user.verified ? 'Verified' : 'Pending'}
                    </span>
                </td>
                <td class="actions-cell">
                    <a href="/dash/admin/users/${user.id}/edit/" class="action-link" title="Edit user">Edit</a>
                    <span class="action-separator">•</span>
                    <a href="/dash/admin/permissions/?user_id=${user.id}" class="action-link" title="Manage permissions">Permissions</a>
                </td>
            </tr>
        `).join('');
        
        usersTbody.innerHTML = rows;
        updatePagination(data);
    }

    function updatePagination(data) {
        // Remove old pagination if exists
        const oldPagination = document.querySelector('.ajax-pagination');
        if (oldPagination) oldPagination.remove();

        if (data.num_pages > 1) {
            const paginationHtml = `
                <div class="pagination ajax-pagination">
                    ${data.has_previous ? `
                        <a href="#" class="pagination-link" data-page="1">« First</a>
                        <a href="#" class="pagination-link" data-page="${data.page - 1}">‹ Previous</a>
                    ` : ''}
                    
                    <span class="pagination-info">
                        Page ${data.page} of ${data.num_pages}
                    </span>
                    
                    ${data.has_next ? `
                        <a href="#" class="pagination-link" data-page="${data.page + 1}">Next ›</a>
                        <a href="#" class="pagination-link" data-page="${data.num_pages}">Last »</a>
                    ` : ''}
                </div>
            `;
            usersTableContainer.insertAdjacentHTML('afterend', paginationHtml);
            
            // Add pagination click handlers
            document.querySelectorAll('.ajax-pagination .pagination-link').forEach(link => {
                link.addEventListener('click', function(e) {
                    e.preventDefault();
                    currentPage = parseInt(this.getAttribute('data-page'));
                    fetchSortedUsers(currentSort, currentPage);
                });
            });
        }
    }

    // Search functionality
    searchInput.addEventListener('input', function(e) {
        clearTimeout(searchTimeout);
        const query = e.target.value.trim();

        if (query.length < 2) {
            searchResults.innerHTML = '';
            usersTableContainer.style.display = 'block';
            isSorting = false;
            return;
        }

        searchTimeout = setTimeout(function() {
            fetch(`${searchUrl}?q=${encodeURIComponent(query)}&sort_by=${encodeURIComponent(currentSort)}`)
                .then(response => response.json())
                .then(data => {
                    if (data.users.length > 0) {
                        usersTableContainer.style.display = 'none';
                        renderSearchResults(data.users);
                    } else {
                        searchResults.innerHTML = '<div class="no-results">No users found matching your search.</div>';
                        usersTableContainer.style.display = 'none';
                    }
                })
                .catch(error => {
                    console.error('Search error:', error);
                    searchResults.innerHTML = '<div class="search-error">Error searching users</div>';
                });
        }, 300);
    });

    function renderSearchResults(users) {
        const table = `
            <table class="table users-table">
                <thead>
                    <tr>
                        <th>#</th>
                        <th>Name</th>
                        <th>Email</th>
                        <th>Role</th>
                        <th>Status</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    ${users.map((user, index) => `
                        <tr>
                            <td class="row-number">${index + 1}</td>
                            <td class="user-name">${escapeHtml(user.name)}</td>
                            <td class="user-email">${escapeHtml(user.email)}</td>
                            <td>
                                <span class="role-badge role-badge--${user.role.toLowerCase()}">
                                    ${capitalize(user.role)}
                                </span>
                            </td>
                            <td>
                                <span class="status-badge status-badge--${user.verified ? 'verified' : 'pending'}">
                                    ${user.verified ? 'Verified' : 'Pending'}
                                </span>
                            </td>
                            <td class="actions-cell">
                                <a href="/dash/admin/users/${user.id}/edit/" class="action-link" title="Edit user">Edit</a>
                                <span class="action-separator">•</span>
                                <a href="/dash/admin/permissions/?user_id=${user.id}" class="action-link" title="Manage permissions">Permissions</a>
                            </td>
                        </tr>
                    `).join('')}
                </tbody>
            </table>
        `;
        searchResults.innerHTML = table;
    }

    function escapeHtml(text) {
        const div = document.createElement('div');
        div.textContent = text;
        return div.innerHTML;
    }

    function capitalize(str) {
        return str.charAt(0).toUpperCase() + str.slice(1);
    }

    // Clear search on focus loss if input is empty
    searchInput.addEventListener('blur', function() {
        if (this.value.trim() === '') {
            searchResults.innerHTML = '';
            usersTableContainer.style.display = 'block';
        }
    });
});
