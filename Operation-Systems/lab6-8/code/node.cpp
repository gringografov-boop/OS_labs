#include <cstdlib>
#include <map>

#include "common.hpp"

int main(int argc, char** argv) {
    if (argc < 2) return 1;
    const int id = std::atoi(argv[1]);
    zmq::context_t ctx(1);
    zmq::socket_t rep(ctx, zmq::socket_type::rep);
    int linger = 0;
    zmq_setsockopt(rep.handle(), ZMQ_LINGER, &linger, sizeof linger);
    try {
        rep.bind(lab::Endpoint(id));
    } catch (const zmq::error_t&) {
        return 2;
    }
    std::map<std::string, long long> dict;
    for (;;) {
        zmq::message_t m;
        if (!rep.recv(m, zmq::recv_flags::none)) continue;
        lab::Msg q = lab::Parse(std::string(static_cast<const char*>(m.data()), m.size()));
        std::string reply;
        bool stop = false;
        if (q.path.empty() || q.path.front() != id) {
            reply = "ERR|misrouted";
        } else {
            q.path.erase(q.path.begin());
            if (!q.path.empty()) {
                // Команда адресована потомку: проверяем его и пересылаем дальше.
                int next = q.path.front();
                std::string r;
                if (!lab::Request(ctx, next, lab::Build("PING", {next}, ""), 500, r))
                    reply = "ERR|unavailable";
                else if (!lab::Request(ctx, next, lab::Build(q.op, q.path, q.payload),
                                       2000 * static_cast<int>(q.path.size()), r))
                    reply = "ERR|unavailable";
                else
                    reply = r;
            } else if (q.op == "PING") {
                reply = "OK|1";
            } else if (q.op == "STOP") {
                reply = "OK|";
                stop = true;
            } else if (q.op == "EXEC") {
                std::istringstream in(q.payload);
                std::string name, val;
                in >> name >> val;
                if (val.empty()) {
                    auto it = dict.find(name);
                    if (it == dict.end())
                        reply = "OK|'" + name + "' not found";
                    else
                        reply = "OK|" + std::to_string(it->second);
                } else {
                    dict[name] = std::stoll(val);
                    reply = "OK|";
                }
            } else {
                reply = "ERR|unknown command";
            }
        }
        (void)rep.send(zmq::buffer(reply), zmq::send_flags::none);
        if (stop) break;
    }
    return 0;
}
