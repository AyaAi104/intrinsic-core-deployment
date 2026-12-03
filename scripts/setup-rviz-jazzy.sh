#!/usr/bin/env bash
# Build the Jazzy mesh service overlay and install the loopback RViz client.
RVIZ_DIR="${RVIZ_DIR:-$HOME/.local/share/intrinsic-rviz}"
env -u LD_LIBRARY_PATH -u PYTHONPATH -u BASH_ENV PATH=/usr/bin:/bin \
  RVIZ_DIR="$RVIZ_DIR" /bin/bash --noprofile --norc -e <<'BUILD_RVIZ'
mkdir -p "$RVIZ_DIR/interface-source/srv"

cat > "$RVIZ_DIR/interface-source/CMakeLists.txt" <<'CMAKE'
cmake_minimum_required(VERSION 3.16)
project(resource_retriever_interfaces)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
rosidl_generate_interfaces(${PROJECT_NAME} "srv/GetResource.srv")
ament_export_dependencies(rosidl_default_runtime)
ament_package()
CMAKE

cat > "$RVIZ_DIR/interface-source/package.xml" <<'PACKAGE'
<?xml version="1.0"?>
<package format="3">
  <name>resource_retriever_interfaces</name>
  <version>0.0.0</version>
  <description>Local Jazzy overlay for the Intrinsic bridge GetResource interface.</description>
  <maintainer email="local@example.invalid">Local build</maintainer>
  <license>Apache-2.0</license>
  <buildtool_depend>ament_cmake</buildtool_depend>
  <build_depend>rosidl_default_generators</build_depend>
  <exec_depend>rosidl_default_runtime</exec_depend>
  <member_of_group>rosidl_interface_packages</member_of_group>
  <export><build_type>ament_cmake</build_type></export>
</package>
PACKAGE

cat > "$RVIZ_DIR/interface-source/srv/GetResource.srv" <<'SERVICE'
string path
string etag
---
int32 ERROR=0
int32 OK=1
int32 NOT_MODIFIED=2
int32 status_code
string error_reason
string expanded_path
string etag
uint8[] body
SERVICE

cat > "$RVIZ_DIR/rviz_mesh_proxy.py" <<'PROXY'
"""Serve Intrinsic meshes to Jazzy RViz from a loopback-only HTTP endpoint."""

from collections import OrderedDict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import re
from threading import Event, Lock, Thread

import rclpy
from rclpy.executors import ExternalShutdownException
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile
from resource_retriever_interfaces.srv import GetResource
from visualization_msgs.msg import MarkerArray


HOST = '127.0.0.1'
PORT = 8123
CACHE_LIMIT = 128 * 1024 * 1024
ORIGIN = 'service:///flowstate_get_resource:'
HTTP_ORIGIN = f'http://{HOST}:{PORT}'
MESH_PATH = re.compile(r'/gltf/[A-Za-z0-9_-]+\.glb')
SOURCE_TOPIC = '/workcell_markers'
OUTPUT_TOPIC = '/workcell_markers_http'


class MeshBridge(Node):
    def __init__(self):
        super().__init__('intrinsic_rviz_jazzy_mesh')
        self.paths = set()
        self.cache = OrderedDict()
        self.cache_bytes = 0
        self.cache_lock = Lock()
        qos = QoSProfile(depth=1, durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.publisher = self.create_publisher(MarkerArray, OUTPUT_TOPIC, qos)
        self.subscription = self.create_subscription(MarkerArray, SOURCE_TOPIC, self.forward, qos)
        self.client = self.create_client(GetResource, '/flowstate_get_resource')

    def forward(self, msg):
        rewritten = 0
        for marker in msg.markers:
            uri = marker.mesh_resource
            if not uri.startswith(ORIGIN):
                continue
            path = uri.removeprefix(ORIGIN)
            if MESH_PATH.fullmatch(path):
                self.paths.add(path)
                marker.mesh_resource = HTTP_ORIGIN + path
                rewritten += 1
        self.publisher.publish(msg)
        self.get_logger().info(
            f'Forwarded {len(msg.markers)} markers ({rewritten} HTTP meshes) to {OUTPUT_TOPIC}.',
            throttle_duration_sec=30.0,
        )

    def read_mesh(self, path):
        if path not in self.paths:
            return HTTPStatus.NOT_FOUND, b''
        with self.cache_lock:
            if path in self.cache:
                self.cache.move_to_end(path)
                return HTTPStatus.OK, self.cache[path]
        if not self.client.service_is_ready():
            return HTTPStatus.SERVICE_UNAVAILABLE, b''
        request = GetResource.Request()
        request.path = path
        ready = Event()
        future = self.client.call_async(request)
        future.add_done_callback(lambda _: ready.set())
        if not ready.wait(timeout=12):
            future.cancel()
            return HTTPStatus.GATEWAY_TIMEOUT, b''
        try:
            response = future.result()
        except Exception as error:
            self.get_logger().error(f'GetResource failed: {error}')
            return HTTPStatus.BAD_GATEWAY, b''
        if response is None or response.status_code != GetResource.Response.OK:
            return HTTPStatus.BAD_GATEWAY, b''
        data = bytes(response.body)
        if not data.startswith(b'glTF'):
            return HTTPStatus.BAD_GATEWAY, b''
        if len(data) <= CACHE_LIMIT:
            with self.cache_lock:
                if path not in self.cache:
                    while self.cache_bytes + len(data) > CACHE_LIMIT:
                        _, removed = self.cache.popitem(last=False)
                        self.cache_bytes -= len(removed)
                    self.cache[path] = data
                    self.cache_bytes += len(data)
        return HTTPStatus.OK, data


class MeshRequest(BaseHTTPRequestHandler):
    def do_GET(self):
        status, contents = self.server.bridge.read_mesh(self.path)
        if status is not HTTPStatus.OK:
            self.send_error(status)
            return
        self.send_response(status)
        self.send_header('Content-Type', 'model/gltf-binary')
        self.send_header('Content-Length', str(len(contents)))
        self.end_headers()
        self.wfile.write(contents)


def main():
    rclpy.init()
    node = MeshBridge()
    try:
        with ThreadingHTTPServer((HOST, PORT), MeshRequest) as server:
            server.bridge = node
            worker = Thread(target=server.serve_forever, daemon=True)
            worker.start()
            node.get_logger().info(f'Serving meshes on {HTTP_ORIGIN}.')
            try:
                rclpy.spin(node)
            except (KeyboardInterrupt, ExternalShutdownException):
                pass
            finally:
                server.shutdown()
                worker.join(timeout=2)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
PROXY

cat > "$RVIZ_DIR/omts-jazzy.rviz" <<'RVIZ_CONFIG'
Panels:
  - Class: rviz_common/Displays
    Name: Displays
  - Class: rviz_common/Views
    Name: Views
Visualization Manager:
  Class: ""
  Displays:
    - Class: rviz_default_plugins/Grid
      Name: Grid
      Enabled: true
      Cell Size: 0.25
      Plane Cell Count: 20
      Reference Frame: <Fixed Frame>
      Value: true
    - Class: rviz_default_plugins/MarkerArray
      Name: OMTS Meshes
      Enabled: true
      Topic:
        Value: /workcell_markers_http
        History Policy: Keep Last
        Depth: 5
        Reliability Policy: Reliable
        Durability Policy: Transient Local
      Value: true
  Enabled: true
  Global Options:
    Background Color: 42; 48; 55
    Fixed Frame: root
    Frame Rate: 30
  Name: root
  Tools:
    - Class: rviz_default_plugins/Interact
    - Class: rviz_default_plugins/MoveCamera
  Value: true
  Views:
    Current:
      Class: rviz_default_plugins/Orbit
      Distance: 4.0
      Focal Point:
        X: 0.25
        Y: 0.0
        Z: 0.6
      Name: Current View
      Near Clip Distance: 0.01
      Pitch: 0.42
      Target Frame: <Fixed Frame>
      Yaw: 0.8
    Saved: ~
Window Geometry:
  Height: 800
  Width: 1200
RVIZ_CONFIG

cat > "$RVIZ_DIR/start-mesh-proxy.sh" <<'START_PROXY'
#!/usr/bin/env bash
set -e
root="$(cd -- "$(dirname -- "$0")" && pwd)"
source /opt/ros/jazzy/setup.bash
overlay="$root/interface-install"
export AMENT_PREFIX_PATH="$overlay${AMENT_PREFIX_PATH:+:$AMENT_PREFIX_PATH}"
export LD_LIBRARY_PATH="$overlay/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PYTHONPATH="$overlay/lib/python3.12/site-packages${PYTHONPATH:+:$PYTHONPATH}"
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
export ZENOH_CONFIG_OVERRIDE='mode="client";connect/endpoints=["tcp/127.0.0.1:17447"]'
exec /usr/bin/python3 -u "$root/rviz_mesh_proxy.py"
START_PROXY

cat > "$RVIZ_DIR/start-rviz.sh" <<'START_RVIZ'
#!/usr/bin/env bash
set -e
root="$(cd -- "$(dirname -- "$0")" && pwd)"
source /opt/ros/jazzy/setup.bash
export RMW_IMPLEMENTATION=rmw_zenoh_cpp
export ZENOH_CONFIG_OVERRIDE='mode="client";connect/endpoints=["tcp/127.0.0.1:17447"]'
export no_proxy="127.0.0.1,localhost${no_proxy:+,$no_proxy}"
export NO_PROXY="127.0.0.1,localhost${NO_PROXY:+,$NO_PROXY}"
exec choom -n 1000 -- ros2 run rviz2 rviz2 -d "$root/omts-jazzy.rviz" --ros-args -r __node:=intrinsic_omts_rviz_jazzy
START_RVIZ

source /opt/ros/jazzy/setup.bash
cmake -S "$RVIZ_DIR/interface-source" -B "$RVIZ_DIR/interface-build" \
  -DCMAKE_INSTALL_PREFIX="$RVIZ_DIR/interface-install" \
  -DPython3_EXECUTABLE=/usr/bin/python3 -DBUILD_TESTING=OFF
cmake --build "$RVIZ_DIR/interface-build" --parallel 3
cmake --install "$RVIZ_DIR/interface-build"
BUILD_RVIZ
