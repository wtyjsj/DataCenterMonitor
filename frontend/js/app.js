const API_BASE = window.location.origin.includes('localhost')
    ? 'http://localhost:8000'
    : '';

let charts = {};

async function fetchJSON(path) {
    const res = await fetch(`${API_BASE}${path}`);
    if (!res.ok) throw new Error(`Failed ${path}: ${res.status}`);
    return res.json();
}

function updateClock() {
    const now = new Date();
    const pad = (n) => String(n).padStart(2, '0');
    document.getElementById('clock').textContent =
        `${now.getFullYear()}-${pad(now.getMonth()+1)}-${pad(now.getDate())} ${pad(now.getHours())}:${pad(now.getMinutes())}:${pad(now.getSeconds())}`;
}

function resizeCharts() {
    Object.values(charts).forEach(c => c && c.resize());
}

async function initOverview() {
    const data = await fetchJSON('/api/overview');
    document.getElementById('kpi-hosts').textContent = data.total_hosts;
    document.getElementById('kpi-cpu').textContent = data.cpu_avg + '%';
    document.getElementById('kpi-mem').textContent = data.mem_avg + ' MB';
    document.getElementById('kpi-iops').textContent = data.disk_iops;
    document.getElementById('kpi-net').textContent = data.net_in + ' MB/s';
    document.getElementById('data-time').textContent = '数据时间: ' + (data.latest_dt || '--');
    return data;
}

async function initHostDistribution() {
    const data = await fetchJSON('/api/hosts/distribution');
    initPie('chart-host-model', data.by_model, 'model', 'count', 'Model');
    initBar('chart-host-location', data.by_location, 'location', 'count', '机房');
}

async function initTopCPU() {
    const data = await fetchJSON('/api/hosts/top?metric=cpu_usage&limit=10');
    initBar('chart-top-cpu', data, 'hostid', 'value', '主机');
}

async function initCpuTrend() {
    const data = await fetchJSON('/api/metrics/cpu');
    const seriesMap = {};
    data.values.forEach(v => {
        if (!seriesMap[v.hostid]) seriesMap[v.hostid] = [];
        seriesMap[v.hostid].push([new Date(v.datetime).getTime(), v.value]);
    });
    const series = Object.keys(seriesMap).map((hid, idx) => ({
        name: hid,
        type: 'line',
        smooth: true,
        symbol: 'none',
        data: seriesMap[hid],
        lineStyle: { width: 1 },
    }));
    initMultiLine('chart-cpu-trend', series, 'CPU 使用率 (%)');
}

async function initMemoryTrend() {
    const data = await fetchJSON('/api/metrics/memory');
    const seriesMap = {};
    data.values.forEach(v => {
        if (!seriesMap[v.mod]) seriesMap[v.mod] = [];
        seriesMap[v.mod].push([new Date(v.datetime).getTime(), v.value]);
    });
    const colorMap = {
        mem_used: '#ff4d4f',
        mem_free: '#52c41a',
        mem_buff: '#faad14',
        mem_cache: '#1890ff',
    };
    const series = Object.keys(seriesMap).map((mod, idx) => ({
        name: mod,
        type: 'line',
        smooth: true,
        symbol: 'none',
        data: seriesMap[mod],
        lineStyle: { width: 2 },
        itemStyle: { color: colorMap[mod] || '#fff' },
    }));
    initMultiLine('chart-mem-trend', series, '内存 (MB)');
}

async function initLoadTrend() {
    const data = await fetchJSON('/api/metrics/load');
    const seriesMap = {};
    data.values.forEach(v => {
        if (!seriesMap[v.mod]) seriesMap[v.mod] = [];
        seriesMap[v.mod].push([new Date(v.datetime).getTime(), v.value]);
    });
    const series = Object.keys(seriesMap).map(mod => ({
        name: mod,
        type: 'line',
        smooth: true,
        symbol: 'none',
        data: seriesMap[mod],
        lineStyle: { width: 2 },
    }));
    initMultiLine('chart-load-trend', series, '系统负载');
}

async function initDiskTrend() {
    const data = await fetchJSON('/api/metrics/disk');
    const seriesMap = {};
    data.values.forEach(v => {
        if (!seriesMap[v.mod]) seriesMap[v.mod] = [];
        seriesMap[v.mod].push([new Date(v.datetime).getTime(), v.value]);
    });
    const series = Object.keys(seriesMap).map(mod => ({
        name: mod,
        type: 'line',
        smooth: true,
        symbol: 'none',
        data: seriesMap[mod],
        lineStyle: { width: 2 },
    }));
    initMultiLine('chart-disk-trend', series, '磁盘指标');
}

async function initMetricDistribution() {
    const data = await fetchJSON('/api/metrics/distribution');
    initPie('chart-metric-tag', data.tags, 'tag', 'count', 'Tag');
}

function initDataRange() {
    const html = `
        <div style="padding:10px; font-size:12px; color:#8a9bb8; line-height:1.8;">
            <p>数据源: Data/ 目录</p>
            <p>host_detail.dat: 20 台主机</p>
            <p>mod_detail.dat: 55 个指标</p>
            <p>disk_tsar.dat: 12,000 条记录</p>
            <p>pref_tsar.dat: 67,200 条记录</p>
            <p style="margin-top:8px; color:#00d4ff;">后续维护仅查看 Data/ 目录</p>
        </div>
    `;
    document.getElementById('chart-data-range').innerHTML = html;
}

function initPie(id, data, nameKey, valueKey, title) {
    const el = document.getElementById(id);
    const chart = echarts.init(el);
    charts[id] = chart;
    const option = {
        backgroundColor: 'transparent',
        tooltip: { trigger: 'item' },
        series: [{
            type: 'pie',
            radius: ['40%', '70%'],
            avoidLabelOverlap: false,
            itemStyle: { borderRadius: 4, borderColor: '#0b0f19', borderWidth: 2 },
            label: { show: true, color: '#e0e6ed', fontSize: 11 },
            data: data.map(d => ({ name: d[nameKey], value: d[valueKey] })),
        }],
        color: ['#00d4ff', '#7b2ff7', '#ff4d4f', '#52c41a', '#faad14', '#13c2c2', '#2f54eb'],
    };
    chart.setOption(option);
}

function initBar(id, data, nameKey, valueKey, title) {
    const el = document.getElementById(id);
    const chart = echarts.init(el);
    charts[id] = chart;
    const names = data.map(d => d[nameKey]);
    const values = data.map(d => d[valueKey]);
    const option = {
        backgroundColor: 'transparent',
        tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
        grid: { left: '3%', right: '4%', bottom: '3%', top: '10%', containLabel: true },
        xAxis: { type: 'category', data: names, axisLabel: { color: '#8a9bb8', fontSize: 10, rotate: names.length > 6 ? 45 : 0 } },
        yAxis: { type: 'value', splitLine: { lineStyle: { color: 'rgba(255,255,255,0.05)' } }, axisLabel: { color: '#8a9bb8' } },
        series: [{
            type: 'bar',
            data: values,
            itemStyle: { borderRadius: [4, 4, 0, 0], color: new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:'#00d4ff'},{offset:1,color:'#7b2ff7'}]) },
        }],
    };
    chart.setOption(option);
}

function initMultiLine(id, series, title) {
    const el = document.getElementById(id);
    const chart = echarts.init(el);
    charts[id] = chart;
    const option = {
        backgroundColor: 'transparent',
        tooltip: { trigger: 'axis' },
        legend: {
            data: series.map(s => s.name),
            textStyle: { color: '#8a9bb8', fontSize: 10 },
            top: 0,
            type: 'scroll',
        },
        grid: { left: '3%', right: '4%', bottom: '3%', top: '15%', containLabel: true },
        xAxis: {
            type: 'time',
            axisLabel: { color: '#8a9bb8', fontSize: 10 },
            splitLine: { show: true, lineStyle: { color: 'rgba(255,255,255,0.05)' } },
        },
        yAxis: {
            type: 'value',
            splitLine: { lineStyle: { color: 'rgba(255,255,255,0.05)' } },
            axisLabel: { color: '#8a9bb8' },
        },
        series: series,
    };
    chart.setOption(option);
}

async function init() {
    updateClock();
    setInterval(updateClock, 1000);
    window.addEventListener('resize', resizeCharts);

    try {
        await initOverview();
        await initHostDistribution();
        await initTopCPU();
        await initCpuTrend();
        await initMemoryTrend();
        await initLoadTrend();
        await initDiskTrend();
        await initMetricDistribution();
        initDataRange();
    } catch (e) {
        console.error('Dashboard init error:', e);
        document.querySelector('.main-content').innerHTML =
            `<div style="color:#ff4d4f;padding:40px;text-align:center;">
                <h3>无法加载数据</h3><p>请确认后端服务已启动 (python backend/main.py)</p>
                <p style="font-size:12px;color:#8a9bb8;">${e.message}</p>
            </div>`;
    }
}

document.addEventListener('DOMContentLoaded', init);
