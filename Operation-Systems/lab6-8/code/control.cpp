#include <algorithm>
#include <cctype>
#include <chrono>
#include <cstdlib>
#include <filesystem>
#include <iostream>
#include <map>
#include <mutex>
#include <thread>

#include "common.hpp"
#include "os/os.h"

namespace {

struct Node {
    int id = 0;
    int parent = -1, left = -1, right = -1;
    os::ProcessHandle proc = nullptr;
};

zmq::context_t g_ctx(1);
std::map<int, Node> g_tree;
int g_root = -1;
std::mutex g_tree_mu, g_out_mu;

void Out(const std::string& s) {
    std::lock_guard<std::mutex> l(g_out_mu);
    std::cout << s << std::endl;
}

// Запуск вычислительного узла через слой os; файл лежит рядом с управляющим.
os::ProcessHandle SpawnNode(int id) {
    const std::filesystem::path self = os::ExecutablePath();
    os::ProcessStartInfo info;
    info.cmd = (self.parent_path() / ("lab678_node" + self.extension().string())).string();
    info.args = {std::to_string(id)};
    return os::CreateProc(info);
}

// Принудительно завершить узел, дождаться его и освободить дескриптор.
void Terminate(os::ProcessHandle& proc) {
    if (!proc) return;
    try {
        if (os::IsProcRunning(proc)) os::KillProc(proc);
        os::WaitProc(proc);
    } catch (const std::exception&) {
    }
    os::CloseProc(proc);
    proc = nullptr;
}

// Путь от корня дерева до узла; вызывать под g_tree_mu.
std::vector<int> PathTo(int id) {
    std::vector<int> p;
    for (int c = id; c != -1; c = g_tree[c].parent) p.push_back(c);
    std::reverse(p.begin(), p.end());
    return p;
}

// Отправка команды узлу по пути; false, если узел или предок недоступен.
bool Send(const std::vector<int>& path, const std::string& op, const std::string& payload, std::string& reply) {
    std::string r;
    if (!lab::Request(g_ctx, path.front(), lab::Build("PING", {path.front()}, ""), 500, r)) return false;
    if (!lab::Request(g_ctx, path.front(), lab::Build(op, path, payload),
                      2000 * static_cast<int>(path.size()) + 1000, r))
        return false;
    if (r.compare(0, 3, "OK|") != 0) return false;
    reply = r.substr(3);
    return true;
}

bool ToInt(const std::string& s, long long& v) {
    if (s.empty()) return false;
    char* end = nullptr;
    v = std::strtoll(s.c_str(), &end, 10);
    return *end == '\0';
}

void Collect(int id, std::vector<int>& order) {
    const Node n = g_tree[id];
    if (n.left != -1) Collect(n.left, order);
    if (n.right != -1) Collect(n.right, order);
    order.push_back(id);
}

void CmdCreate(long long id) {
    std::lock_guard<std::mutex> l(g_tree_mu);
    if (id < 0 || id >= lab::kMaxId) {
        Out("Error: Invalid id");
        return;
    }
    int nid = static_cast<int>(id);
    if (g_tree.count(nid)) {
        Out("Error: Already exists");
        return;
    }
    // Место в дереве поиска: слева меньшие id, справа большие.
    int parent = -1;
    bool left = false;
    for (int c = g_root; c != -1;) {
        parent = c;
        left = nid < c;
        c = left ? g_tree[c].left : g_tree[c].right;
    }
    std::string tmp;
    if (parent != -1 && !Send(PathTo(parent), "PING", "", tmp)) {
        Out("Error: Parent is unavailable");
        return;
    }
    os::ProcessHandle proc = nullptr;
    try {
        proc = SpawnNode(nid);
    } catch (const std::exception& e) {
        Out(std::string("Error: Cannot start node: ") + e.what());
        return;
    }
    bool ready = false;
    for (int i = 0; i < 100 && !ready; ++i) {
        std::string r;
        ready = lab::Request(g_ctx, nid, lab::Build("PING", {nid}, ""), 200, r);
        if (!ready) {
            if (!os::IsProcRunning(proc)) break;
            std::this_thread::sleep_for(std::chrono::milliseconds(50));
        }
    }
    if (!ready) {
        Terminate(proc);
        Out("Error: Node did not start");
        return;
    }
    Node n;
    n.id = nid;
    n.parent = parent;
    n.proc = proc;
    g_tree[nid] = n;
    if (parent == -1)
        g_root = nid;
    else if (left)
        g_tree[parent].left = nid;
    else
        g_tree[parent].right = nid;
    Out("Ok: " + std::to_string(os::ProcId(proc)));
}

void CmdRemove(long long id) {
    std::lock_guard<std::mutex> l(g_tree_mu);
    if (id < 0 || !g_tree.count(static_cast<int>(id))) {
        Out("Error: Not found");
        return;
    }
    int nid = static_cast<int>(id);
    std::string tmp;
    if (!Send(PathTo(nid), "PING", "", tmp)) {
        Out("Error: Node is unavailable");
        return;
    }
    // Удаляется узел вместе с поддеревом: потомки достижимы только через него.
    std::vector<int> order;
    Collect(nid, order);
    for (int x : order) {
        Send(PathTo(x), "STOP", "", tmp);
        Terminate(g_tree[x].proc);
    }
    const Node n = g_tree[nid];
    if (n.parent == -1) {
        g_root = -1;
    } else {
        Node& p = g_tree[n.parent];
        if (p.left == nid)
            p.left = -1;
        else
            p.right = -1;
    }
    for (int x : order) g_tree.erase(x);
    Out("Ok");
}

void CmdExec(long long id, std::vector<std::string> args) {
    const std::string ids = std::to_string(id);
    std::vector<int> path;
    {
        std::lock_guard<std::mutex> l(g_tree_mu);
        if (id < 0 || !g_tree.count(static_cast<int>(id))) {
            Out("Error:" + ids + ": Not found");
            return;
        }
        path = PathTo(static_cast<int>(id));
    }
    std::string reply;
    if (!Send(path, "EXEC", args.size() == 2 ? args[0] + " " + args[1] : args[0], reply)) {
        Out("Error:" + ids + ": Node is unavailable");
        return;
    }
    Out(reply.empty() ? "Ok:" + ids : "Ok:" + ids + ": " + reply);
}

void CmdPing(long long id) {
    std::vector<int> path;
    {
        std::lock_guard<std::mutex> l(g_tree_mu);
        if (id < 0 || !g_tree.count(static_cast<int>(id))) {
            Out("Error: Not found");
            return;
        }
        path = PathTo(static_cast<int>(id));
    }
    std::string reply;
    Out(Send(path, "PING", "", reply) ? "Ok: 1" : "Ok: 0");
}

}  // namespace

int main() {
    std::vector<std::thread> threads;
    std::string line;
    while (std::getline(std::cin, line)) {
        std::istringstream in(line);
        std::vector<std::string> t;
        for (std::string w; in >> w;) t.push_back(w);
        if (t.empty()) continue;
        if (t[0] == "exit") break;
        long long id = 0;
        if (t.size() < 2 || !ToInt(t[1], id)) {
            Out("Error: Invalid command");
            continue;
        }
        if (t[0] == "create") {
            CmdCreate(id);  // родитель в топологии 3 не задаётся пользователем
        } else if (t[0] == "remove") {
            CmdRemove(id);
        } else if (t[0] == "ping") {
            threads.emplace_back(CmdPing, id);
        } else if (t[0] == "exec") {
            std::vector<std::string> a(t.begin() + 2, t.end());
            long long v = 0;
            bool ok = (a.size() == 1 || a.size() == 2) &&
                      std::all_of(a[0].begin(), a[0].end(), [](unsigned char ch) { return std::isalnum(ch) != 0; }) &&
                      (a.size() == 1 || ToInt(a[1], v));
            if (!ok)
                Out("Error:" + t[1] + ": Invalid arguments");
            else
                threads.emplace_back(CmdExec, id, a);
        } else {
            Out("Error: Unknown command");
        }
    }
    for (auto& th : threads) th.join();
    std::lock_guard<std::mutex> l(g_tree_mu);
    for (auto& kv : g_tree) Terminate(kv.second.proc);
    return 0;
}
