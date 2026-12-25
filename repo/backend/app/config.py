"""站点安装配置（安装时由安装包写入局域网 IP 与端口）。"""
import os
import configparser
from pathlib import Path


def _config_path() -> Path:
    """site.ini 位置：优先环境变量，否则取安装根目录下 config\\site.ini。"""
    env = os.environ.get('CONTRACT_LEDGER_SITE_CONFIG')
    if env:
        return Path(env)
    # 本文件位于 <安装根>\\backend\\app\\config.py，parents[2] 即安装根。
    return Path(__file__).resolve().parents[2] / 'config' / 'site.ini'


def load_site_config() -> dict:
    """读取站点配置，缺省回退到本机回环与 8000 端口。"""
    cfg = configparser.ConfigParser()
    path = _config_path()
    if path.is_file():
        cfg.read(path, encoding='utf-8')

    lan_ip = (cfg.get('site', 'lan_ip', fallback='127.0.0.1') or '').strip() or '127.0.0.1'
    port = (cfg.get('site', 'port', fallback='8000') or '').strip() or '8000'
    return {'lan_ip': lan_ip, 'port': port, 'config_path': str(path)}


def site_access_info() -> dict:
    """供前端展示的局域网访问信息。"""
    cfg = load_site_config()
    lan_ip, port = cfg['lan_ip'], cfg['port']
    return {
        'lan_ip': lan_ip,
        'port': port,
        'lan_url': f'http://{lan_ip}:{port}',
    }
