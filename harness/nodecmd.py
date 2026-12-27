import subprocess
NODE = {"node1": ("105","node1"), "node2": ("106","node2"), "node3": ("107","node3"),
        "old1": ("107","old"), "old2": ("106","old2")}

def ssh(ip, cmd, timeout=180, input_bytes=None):
    return subprocess.run(["/tmp/nssh", ip, cmd], input=input_bytes,
                          capture_output=True, timeout=timeout)

def sh(ip, cmd, timeout=180):
    return ssh(ip, cmd, timeout).stdout.decode(errors="replace")

def stop(node):
    ip,d = NODE[node]
    return sh(ip, "cd ~/xrc-mn/%s && ./stop.sh" % d)

def start(node, args=""):
    ip,d = NODE[node]
    return sh(ip, "cd ~/xrc-mn/%s && ./start.sh %s" % (d, args))

def set_generate(node, value):
    ip,d = NODE[node]
    return sh(ip, "sed -i 's/node.generate.block.enable = .*/node.generate.block.enable = %s/' ~/xrc-mn/%s/xdag-devnet.conf" % (value, d))
