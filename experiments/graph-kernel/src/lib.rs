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
