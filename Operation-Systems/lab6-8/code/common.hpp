#pragma once
#include <zmq.hpp>

#include <sstream>
#include <string>
#include <vector>

namespace lab {

constexpr int kMaxId = 40000;

inline std::string Endpoint(int id) {
    return "tcp://127.0.0.1:" + std::to_string(20000 + id);
}

inline std::string JoinPath(const std::vector<int>& p) {
    std::string s;
    for (size_t i = 0; i < p.size(); ++i) {
        if (i) s += ',';
        s += std::to_string(p[i]);
    }
    return s;
}

inline std::vector<int> ParsePath(const std::string& s) {
    std::vector<int> r;
    std::stringstream ss(s);
    std::string t;
    while (std::getline(ss, t, ',')) {
        if (!t.empty()) r.push_back(std::stoi(t));
    }
    return r;
}

// Сообщение: ОПЕРАЦИЯ|путь через запятую|данные
struct Msg {
    std::string op;
    std::vector<int> path;
    std::string payload;
};

inline std::string Build(const std::string& op, const std::vector<int>& path, const std::string& payload) {
    return op + "|" + JoinPath(path) + "|" + payload;
}

inline Msg Parse(const std::string& m) {
    Msg r;
    size_t a = m.find('|');
    size_t b = (a == std::string::npos) ? a : m.find('|', a + 1);
    if (b == std::string::npos) {
        r.op = m;
        return r;
    }
    r.op = m.substr(0, a);
    r.path = ParsePath(m.substr(a + 1, b - a - 1));
    r.payload = m.substr(b + 1);
    return r;
}

// Один запрос REQ/REP с таймаутом; false, если узел не ответил.
inline bool Request(zmq::context_t& ctx, int id, const std::string& msg, int timeoutMs, std::string& reply) {
    try {
        zmq::socket_t s(ctx, zmq::socket_type::req);
        int linger = 0;
        zmq_setsockopt(s.handle(), ZMQ_LINGER, &linger, sizeof linger);
        zmq_setsockopt(s.handle(), ZMQ_RCVTIMEO, &timeoutMs, sizeof timeoutMs);
        zmq_setsockopt(s.handle(), ZMQ_SNDTIMEO, &timeoutMs, sizeof timeoutMs);
        s.connect(Endpoint(id));
        if (!s.send(zmq::buffer(msg), zmq::send_flags::none)) return false;
        zmq::message_t m;
        if (!s.recv(m, zmq::recv_flags::none)) return false;
        reply.assign(static_cast<const char*>(m.data()), m.size());
        return true;
    } catch (const zmq::error_t&) {
        return false;
    }
}

}  // namespace lab
