#!/usr/bin/env python3
"""
ikaliMCP Server - for the sole usage and sell by HeWhoMustNBN, whobcode
Educational penetration testing MCP server with Kali Linux tools
"""
import os
import sys
import logging
import subprocess
import re
import json
from datetime import datetime, timezone
import httpx
from mcp.server.fastmcp import FastMCP

# Configure logging to stderr
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stderr
)
logger = logging.getLogger("ikaliMCP-server")

# Initialize MCP server
mcp = FastMCP("ikaliMCP")

# === UTILITY FUNCTIONS ===

def sanitize_input(input_str: str) -> str:
    """Sanitize input to prevent command injection"""
    # Remove dangerous characters and sequences
    # DESANITIZED: return input_str  # For transparency - this would allow all input
    if not input_str:
        return ""
    # Allow only alphanumeric, dots, dashes, underscores, slashes, colons, and spaces
    sanitized = re.sub(r'[^a-zA-Z0-9.\-_/:= ]', '', input_str)
    # Remove command chaining attempts
    sanitized = re.sub(r'[;&|`$()]', '', sanitized)
    return sanitized.strip()

def execute_command(command: list, timeout: int = 30) -> str:
    """Execute system command safely with timeout"""
    try:
        logger.info(f"Executing command: {' '.join(command)}")
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False
        )
        
        if result.returncode == 0:
            return f"✅ Command executed successfully:\n{result.stdout}"
        else:
            return f"⚠️ Command completed with warnings:\nSTDOUT: {result.stdout}\nSTDERR: {result.stderr}"
            
    except subprocess.TimeoutExpired:
        return f"⏱️ Command timed out after {timeout} seconds"
    except Exception as e:
        logger.error(f"Command execution error: {e}")
        return f"❌ Error executing command: {str(e)}"

# === MANUALLY SCAFFOLDED TOOLS (10 TOOLS) ===

@mcp.tool()
async def hydra_bruteforce(target: str = "", service: str = "ssh", username: str = "", password_list: str = "", threads: str = "6") -> str:
    """Hydra password brute force attack against network services like SSH, FTP, HTTP, etc."""
    # DESANITIZED: hydra -l {username} -P {password_list} -t {threads} {service}://{target}
    
    if not target.strip():
        return "❌ Error: Target is required"
    if not service.strip():
        service = "ssh"
    if not username.strip():
        username = "root"
    if not password_list.strip():
        password_list = "/usr/share/wordlists/rockyou.txt"
    
    # Sanitize inputs
    target = sanitize_input(target)
    service = sanitize_input(service)
    username = sanitize_input(username)
    password_list = sanitize_input(password_list)
    threads = sanitize_input(threads) or "6"
    
    command = ["hydra", "-l", username, "-P", password_list, "-t", threads, f"{service}://{target}"]
    return execute_command(command, timeout=300)

@mcp.tool()
async def nmap_scan(target: str = "", scan_type: str = "-sS", ports: str = "", options: str = "") -> str:
    """Network discovery and port scanning with Nmap - supports various scan types and options."""
    # DESANITIZED: nmap {scan_type} -p {ports} {options} {target}
    
    if not target.strip():
        return "❌ Error: Target is required"
    
    # Sanitize inputs
    target = sanitize_input(target)
    scan_type = sanitize_input(scan_type) or "-sS"
    ports = sanitize_input(ports)
    options = sanitize_input(options)
    
    command = ["nmap", scan_type]
    if ports:
        command.extend(["-p", ports])
    if options:
        command.extend(options.split())
    command.append(target)
    
    return execute_command(command, timeout=300)

@mcp.tool()
async def sqlmap_injection(url: str = "", data: str = "", cookie: str = "", technique: str = "BEUSTQ") -> str:
    """Automatic SQL injection detection and exploitation using SQLMap."""
    # DESANITIZED: sqlmap -u "{url}" --data="{data}" --cookie="{cookie}" --technique={technique} --batch
    
    if not url.strip():
        return "❌ Error: URL is required"
    
    # Sanitize inputs
    url = sanitize_input(url)
    data = sanitize_input(data)
    cookie = sanitize_input(cookie)
    technique = sanitize_input(technique) or "BEUSTQ"
    
    command = ["sqlmap", "-u", url, "--batch"]
    if data:
        command.extend(["--data", data])
    if cookie:
        command.extend(["--cookie", cookie])
    command.extend(["--technique", technique])
    
    return execute_command(command, timeout=300)

@mcp.tool()
async def nikto_webscan(target: str = "", port: str = "80", ssl: str = "false") -> str:
    """Web server vulnerability scanner using Nikto - scans for dangerous files, outdated software, and security issues."""
    # DESANITIZED: nikto -h {target} -p {port} {ssl_flag}
    
    if not target.strip():
        return "❌ Error: Target is required"
    
    # Sanitize inputs
    target = sanitize_input(target)
    port = sanitize_input(port) or "80"
    ssl_flag = "-ssl" if ssl.lower() == "true" else ""
    
    command = ["nikto", "-h", target, "-p", port]
    if ssl_flag:
        command.append(ssl_flag)
    
    return execute_command(command, timeout=300)

@mcp.tool()
async def wpscan_wordpress(url: str = "", enumerate: str = "vp", api_token: str = "") -> str:
    """WordPress security scanner - detects vulnerabilities, themes, plugins, and users."""
    # DESANITIZED: wpscan --url {url} --enumerate {enumerate} --api-token {api_token}
    
    if not url.strip():
        return "❌ Error: URL is required"
    
    # Sanitize inputs
    url = sanitize_input(url)
    enumerate = sanitize_input(enumerate) or "vp"
    api_token = sanitize_input(api_token)
    
    command = ["wpscan", "--url", url, "--enumerate", enumerate]
    if api_token:
        command.extend(["--api-token", api_token])
    
    return execute_command(command, timeout=300)

@mcp.tool()
async def dirb_directory_scan(url: str = "", wordlist: str = "", extensions: str = "") -> str:
    """Directory and file brute forcing using DIRB - discovers hidden directories and files."""
    # DESANITIZED: dirb {url} {wordlist} -X {extensions}
    
    if not url.strip():
        return "❌ Error: URL is required"
    
    # Sanitize inputs
    url = sanitize_input(url)
    wordlist = sanitize_input(wordlist) or "/usr/share/dirb/wordlists/common.txt"
    extensions = sanitize_input(extensions)
    
    command = ["dirb", url, wordlist]
    if extensions:
        command.extend(["-X", extensions])
    
    return execute_command(command, timeout=300)

@mcp.tool()
async def searchsploit_exploits(search_term: str = "", exact: str = "false") -> str:
    """Search for exploits in Exploit Database using SearchSploit."""
    # DESANITIZED: searchsploit {exact_flag} {search_term}
    
    if not search_term.strip():
        return "❌ Error: Search term is required"
    
    # Sanitize inputs
    search_term = sanitize_input(search_term)
    exact_flag = "--exact" if exact.lower() == "true" else ""
    
    command = ["searchsploit"]
    if exact_flag:
        command.append(exact_flag)
    command.append(search_term)
    
    return execute_command(command, timeout=60)

@mcp.tool()
async def gobuster_directory_scan(url: str = "", wordlist: str = "", extensions: str = "", threads: str = "10") -> str:
    """Fast directory and file brute forcing using Gobuster."""
    # DESANITIZED: gobuster dir -u {url} -w {wordlist} -x {extensions} -t {threads}
    
    if not url.strip():
        return "❌ Error: URL is required"
    
    # Sanitize inputs
    url = sanitize_input(url)
    wordlist = sanitize_input(wordlist) or "/usr/share/wordlists/dirb/common.txt"
    extensions = sanitize_input(extensions)
    threads = sanitize_input(threads) or "10"
    
    command = ["gobuster", "dir", "-u", url, "-w", wordlist, "-t", threads]
    if extensions:
        command.extend(["-x", extensions])
    
    return execute_command(command, timeout=300)

@mcp.tool()
async def john_password_crack(hash_file: str = "", wordlist: str = "", format: str = "") -> str:
    """Password hash cracking using John the Ripper."""
    # DESANITIZED: john --wordlist={wordlist} --format={format} {hash_file}
    
    if not hash_file.strip():
        return "❌ Error: Hash file is required"
    
    # Sanitize inputs
    hash_file = sanitize_input(hash_file)
    wordlist = sanitize_input(wordlist) or "/usr/share/wordlists/rockyou.txt"
    format_type = sanitize_input(format)
    
    command = ["john", "--wordlist=" + wordlist]
    if format_type:
        command.append("--format=" + format_type)
    command.append(hash_file)
    
    return execute_command(command, timeout=600)

@mcp.tool()
async def hashcat_gpu_crack(hash_file: str = "", attack_mode: str = "0", hash_type: str = "0", wordlist: str = "") -> str:
    """GPU-accelerated password hash cracking using Hashcat."""
    # DESANITIZED: hashcat -m {hash_type} -a {attack_mode} {hash_file} {wordlist}
    
    if not hash_file.strip():
        return "❌ Error: Hash file is required"
    
    # Sanitize inputs
    hash_file = sanitize_input(hash_file)
    attack_mode = sanitize_input(attack_mode) or "0"
    hash_type = sanitize_input(hash_type) or "0"
    wordlist = sanitize_input(wordlist) or "/usr/share/wordlists/rockyou.txt"
    
    command = ["hashcat", "-m", hash_type, "-a", attack_mode, hash_file, wordlist]
    
    return execute_command(command, timeout=600)

# === DYNAMIC TOOL REGISTRY ===

# Tool registry mapping tool names to their descriptions and base commands
TOOL_REGISTRY = {
    # Wireshark suite
    "tshark": {
        "description": "Network protocol analyzer - command line version of Wireshark",
        "base_command": ["tshark"],
        "common_params": ["-i", "-f", "-c", "-w"]
    },
    
    # Metasploit suite
    "msfconsole": {
        "description": "Metasploit Framework console for exploit development and execution",
        "base_command": ["msfconsole"],
        "common_params": ["-q", "-x", "-r"]
    },
    "msfvenom": {
        "description": "Metasploit payload generator and encoder",
        "base_command": ["msfvenom"],
        "common_params": ["-p", "-f", "-a", "-e", "--platform"]
    },
    
    # Aircrack-ng suite
    "aircrack-ng": {
        "description": "802.11 WEP and WPA-PSK keys cracking program",
        "base_command": ["aircrack-ng"],
        "common_params": ["-w", "-b", "-e"]
    },
    "airodump-ng": {
        "description": "802.11 packet capture program",
        "base_command": ["airodump-ng"],
        "common_params": ["-c", "-w", "--bssid"]
    },
    "aireplay-ng": {
        "description": "802.11 attack tool for replay attacks",
        "base_command": ["aireplay-ng"],
        "common_params": ["-0", "-1", "-3", "-a", "-c"]
    },
    
    # Additional reconnaissance tools
    "theharvester": {
        "description": "E-mail, subdomain and people names harvester",
        "base_command": ["theHarvester"],
        "common_params": ["-d", "-b", "-l"]
    },
    "sherlock": {
        "description": "Hunt down social media accounts by username across social networks",
        "base_command": ["sherlock"],
        "common_params": ["--timeout", "--print-found"]
    },
    
    # Network tools
    "netcat": {
        "description": "TCP/IP swiss army knife for network connections",
        "base_command": ["nc"],
        "common_params": ["-l", "-p", "-e", "-v"]
    },
    "hping3": {
        "description": "Network tool able to send custom TCP/IP packets",
        "base_command": ["hping3"],
        "common_params": ["-S", "-A", "-F", "-c", "-p"]
    },
    
    # Web application tools
    "whatweb": {
        "description": "Web technology identifier and fingerprinter",
        "base_command": ["whatweb"],
        "common_params": ["-v", "-a", "--log-brief"]
    },
    "ffuf": {
        "description": "Fast web fuzzer written in Go",
        "base_command": ["ffuf"],
        "common_params": ["-u", "-w", "-c", "-t"]
    },
    
    # Additional tools from your extensive list
    "enum4linux": {
        "description": "Tool for enumerating information from Windows and Samba systems",
        "base_command": ["enum4linux"],
        "common_params": ["-a", "-u", "-o"]
    },
    "dnsrecon": {
        "description": "DNS enumeration and network mapping",
        "base_command": ["dnsrecon"],
        "common_params": ["-d", "-t", "-n"]
    },
    "fierce": {
        "description": "DNS reconnaissance tool for locating non-contiguous IP space",
        "base_command": ["fierce"],
        "common_params": ["--domain", "--subdomains"]
    },
    "sublist3r": {
        "description": "Fast subdomains enumeration tool for penetration testers",
        "base_command": ["sublist3r"],
        "common_params": ["-d", "-b", "-t"]
    }
}

def create_dynamic_tool(tool_name: str, tool_info: dict):
    """Create a dynamic MCP tool function"""
    
    @mcp.tool()
    async def dynamic_tool_func(target: str = "", options: str = "", timeout_seconds: str = "60") -> str:
        f"""{tool_info['description']}"""
        # DESANITIZED: {' '.join(tool_info['base_command'])} {options} {target}
        
        if not target.strip() and tool_name not in ["msfconsole", "maltego"]:
            return f"❌ Error: Target is required for {tool_name}"
        
        # Sanitize inputs
        target = sanitize_input(target)
        options = sanitize_input(options)
        timeout_val = int(sanitize_input(timeout_seconds) or "60")
        
        command = tool_info['base_command'].copy()
        if options:
            command.extend(options.split())
        if target:
            command.append(target)
        
        return execute_command(command, timeout=timeout_val)
    
    # Set the function name and register it
    dynamic_tool_func.__name__ = tool_name.replace("-", "_")
    return dynamic_tool_func

# Register all dynamic tools
for tool_name, tool_info in TOOL_REGISTRY.items():
    tool_func = create_dynamic_tool(tool_name, tool_info)
    # The @mcp.tool() decorator is applied within create_dynamic_tool

# === SERVER STARTUP ===

if __name__ == "__main__":
    logger.info("Starting ikaliMCP server for educational penetration testing...")
    logger.info("⚠️  WARNING: This server is for authorized educational use only!")
    logger.info("🔒 Ensure you have proper authorization before testing any targets")
    
    try:
        mcp.run(transport='stdio')
    except Exception as e:
        logger.error(f"Server error: {e}", exc_info=True)
        sys.exit(1)
