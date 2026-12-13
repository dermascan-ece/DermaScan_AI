use std::sync::Mutex;
struct Graph {
    parent: Vec<usize>,
    count: u32,
}
impl Graph {
    fn new(n: usize) -> Self {
        Self {
            parent: (0..n).collect(),
            count: n as u32,
        }
    }
    fn find(&mut self, mut a: usize) -> usize {
        while self.parent[a] != a {
            self.parent[a] = self.parent[self.parent[a]];
            a = self.parent[a]
        }
        a
    }
    fn link(&mut self, a: usize, b: usize) -> bool {
        if a >= self.parent.len() || b >= self.parent.len() {
            return false;
        }
        let x = self.find(a);
        let y = self.find(b);
        if x != y {
            self.parent[x] = y;
            self.count -= 1
        }
        true
    }
}
static GRAPH: Mutex<Option<Graph>> = Mutex::new(None);
// Experimental bulk ABI only. Never imported by the production dashboard.
static EDGE_BUFFER: Mutex<Vec<u32>> = Mutex::new(Vec::new());
#[unsafe(no_mangle)]
pub extern "C" fn graph_buffer(length: u32) -> u32 {
    if length > 2_000_000 {
        return 0;
    }
    let mut buffer = EDGE_BUFFER.lock().unwrap();
    *buffer = vec![0; length as usize];
    buffer.as_mut_ptr() as usize as u32
}
#[unsafe(no_mangle)]
pub extern "C" fn graph_components_bulk(n: u32, pair_count: u32) -> u32 {
    let buffer = EDGE_BUFFER.lock().unwrap();
    if n > 1_000_000 || pair_count > 1_000_000 || buffer.len() != pair_count as usize * 2 {
        return u32::MAX;
    }
    let mut graph = Graph::new(n as usize);
    for pair in buffer.as_chunks::<2>().0 {
        if !graph.link(pair[0] as usize, pair[1] as usize) {
            return u32::MAX;
        }
    }
    graph.count
}
#[unsafe(no_mangle)]
pub extern "C" fn graph_init(n: u32) -> u32 {
    if n > 1_000_000 {
        return 0;
    }
    *GRAPH.lock().unwrap() = Some(Graph::new(n as usize));
    1
}
#[unsafe(no_mangle)]
pub extern "C" fn graph_link(a: u32, b: u32) -> u32 {
    GRAPH
        .lock()
        .unwrap()
        .as_mut()
        .map(|g| g.link(a as usize, b as usize) as u32)
        .unwrap_or(0)
}
#[unsafe(no_mangle)]
pub extern "C" fn graph_count() -> u32 {
    GRAPH
        .lock()
        .unwrap()
        .as_ref()
        .map(|g| g.count)
        .unwrap_or(u32::MAX)
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn bulk_validates_shape_and_endpoints() {
        *EDGE_BUFFER.lock().unwrap() = vec![0, 1, 1, 2];
        assert_eq!(graph_components_bulk(4, 2), 2);
        assert_eq!(graph_components_bulk(4, 1), u32::MAX);
        *EDGE_BUFFER.lock().unwrap() = vec![0, 4];
        assert_eq!(graph_components_bulk(4, 1), u32::MAX);
        *EDGE_BUFFER.lock().unwrap() = vec![];
        assert_eq!(graph_components_bulk(0, 0), 0);
        assert_eq!(graph_components_bulk(1_000_001, 0), u32::MAX);
        assert_eq!(graph_buffer(2_000_001), 0);
    }
    #[test]
    fn components_and_invalid_edges() {
        let mut g = Graph::new(4);
        assert!(g.link(0, 1));
        assert!(g.link(1, 2));
        assert!(g.link(0, 2));
        assert_eq!(g.count, 2);
        assert!(!g.link(4, 0));
        assert_eq!(g.count, 2);
    }
    #[test]
    fn empty_and_chain() {
        assert_eq!(Graph::new(0).count, 0);
        let mut g = Graph::new(10000);
        for i in 1..10000 {
            assert!(g.link(i - 1, i));
        }
        assert_eq!(g.count, 1);
    }
}
