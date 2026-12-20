// Banco de bloques para el motor y Redpiler de MCHPRS 0.5.2.
use mchprs_blocks::block_entities::BlockEntity;
use mchprs_blocks::{BlockPos, blocks::Block};
use mchprs_redpiler::{Compiler, CompilerOptions};
use mchprs_schematic::{load_schematic, paste_clipboard};
use mchprs_world::{TickPriority, World, storage::Chunk, testing::TestWorld};
use std::collections::HashMap;
use std::{
    env,
    io::{self, BufRead},
    path::Path,
};

// TestWorld busca cada evento en todo el vector. Con millones de bloques,
// mantener la multiplicidad por posición sin cambiar la prioridad ni el orden.
struct BenchWorld {
    inner: TestWorld,
    pending: HashMap<BlockPos, usize>,
}

impl World for BenchWorld {
    fn get_block_raw(&self, pos: BlockPos) -> u32 {
        self.inner.get_block_raw(pos)
    }
    fn set_block_raw(&mut self, pos: BlockPos, id: u32) -> bool {
        self.inner.set_block_raw(pos, id)
    }
    fn delete_block_entity(&mut self, pos: BlockPos) {
        self.inner.delete_block_entity(pos)
    }
    fn get_block_entity(&self, pos: BlockPos) -> Option<&BlockEntity> {
        self.inner.get_block_entity(pos)
    }
    fn set_block_entity(&mut self, pos: BlockPos, entity: BlockEntity) {
        self.inner.set_block_entity(pos, entity)
    }
    fn get_chunk(&self, x: i32, z: i32) -> Option<&Chunk> {
        self.inner.get_chunk(x, z)
    }
    fn get_chunk_mut(&mut self, x: i32, z: i32) -> Option<&mut Chunk> {
        self.inner.get_chunk_mut(x, z)
    }
    fn schedule_tick(&mut self, pos: BlockPos, delay: u32, priority: TickPriority) {
        *self.pending.entry(pos).or_default() += 1;
        self.inner.schedule_tick(pos, delay, priority);
    }
    fn pending_tick_at(&mut self, pos: BlockPos) -> bool {
        self.pending.contains_key(&pos)
    }
}

fn power(world: &BenchWorld, pos: BlockPos) -> bool {
    match world.get_block(pos) {
        Block::Lever { powered, .. } | Block::StoneButton { powered, .. } => powered,
        Block::Repeater(rep) => rep.powered,
        Block::RedstoneLamp { lit } | Block::RedstoneWallTorch { lit, .. } => lit,
        other => panic!("{pos:?}: bloque de prueba inesperado {other:?}"),
    }
}

fn tick(world: &mut BenchWorld) {
    let queue = &mut world.inner.to_be_ticked;
    for entry in queue.iter_mut() {
        entry.ticks_left = entry.ticks_left.saturating_sub(1);
    }
    queue.sort_by_key(|e| (e.ticks_left, e.tick_priority));
    loop {
        let queue = &mut world.inner.to_be_ticked;
        let end = queue.iter().take_while(|e| e.ticks_left == 0).count();
        if end == 0 {
            break;
        }
        for entry in queue.drain(..end).collect::<Vec<_>>() {
            let pos = entry.pos;
            let n = world.pending.get_mut(&pos).unwrap();
            *n -= 1;
            if *n == 0 {
                world.pending.remove(&pos);
            }
            mchprs_redstone::tick(world.get_block(pos), world, pos);
        }
    }
}

// Plot de demostración independiente, anclado cerca de la aparición inicial.
fn snapshot(world: &TestWorld, size: [i32; 3], origin: BlockPos, path: &str, rom: bool) {
    use mchprs_save_data::plot_data::{ChunkData, PlotData, Tps, WorldSendRate};
    let mut plot = TestWorld::new(32, 24, 32);
    for chunk in plot.chunks.iter_mut() {
        for x in 0..16 {
            for z in 0..16 {
                for y in 0..8 {
                    chunk.set_block(x, y, z, Block::Sandstone.get_id());
                }
            }
        }
    }
    let [width, height, depth] = size;
    assert!(origin.x >= 0 && origin.x + width <= 512 && origin.z >= 0 && origin.z + depth <= 512);
    assert!(origin.y >= 8 && origin.y + height <= 384);
    // Meseta maciza que sostiene el laboratorio a la altura de aparición.
    for x in origin.x - 5..origin.x + width + 5 {
        for z in origin.z - 9..origin.z + depth + 5 {
            for y in 8..origin.y {
                plot.set_block(BlockPos::new(x, y, z), Block::Sandstone);
            }
        }
    }
    for y in 0..height {
        for z in 0..depth {
            for x in 0..width {
                let block = world.get_block_raw(BlockPos::new(x, y, z));
                let pos = BlockPos::new(x, y, z);
                if let Some(entity) = world.get_block_entity(pos) {
                    plot.set_block_entity(origin + pos, entity.clone());
                }
                if block != 0 {
                    plot.set_block_raw(
                        BlockPos::new(origin.x + x, origin.y + y, origin.z + z),
                        block,
                    );
                }
            }
        }
    }
    if rom {
        // Pasarela de aparición al norte del montaje.
        for x in 125..132 {
            for z in 124..=origin.z {
                plot.set_block(BlockPos::new(x, 127, z), Block::StoneBricks);
            }
        }
        let center = origin.x + width / 2;
        let sign = |plot: &mut TestWorld, pos: BlockPos, lines: [&str; 4]| {
            use mchprs_blocks::block_entities::{BlockEntity, SignBlockEntity};
            plot.set_block(pos, Block::from_name("minecraft:oak_sign").unwrap());
            let front_rows = lines.map(|line| format!(r#"{{"text":"{line}"}}"#));
            plot.set_block_entity(
                pos,
                BlockEntity::Sign(Box::new(SignBlockEntity {
                    back_rows: front_rows.clone(),
                    front_rows,
                })),
            );
        };
        sign(
            &mut plot,
            BlockPos::new(126, 128, 129),
            ["ROM256 x 32", "2 bancos", "Palancas abajo", "Luces arriba"],
        );
        for x in center - 1..=center + 1 {
            for z in origin.z + 1..=origin.z + 31 {
                plot.set_block(BlockPos::new(x, origin.y + 4, z), Block::StoneBricks);
            }
        }
        for i in 0..8 {
            sign(
                &mut plot,
                BlockPos::new(center - 1, origin.y + 5, origin.z + 2 + 4 * i),
                [&format!("A[{i}]"), &format!("peso {}", 1 << i), "", ""],
            );
        }
        let lamp_y = origin.y + height - 4;
        for i in (0..32).step_by(4) {
            sign(
                &mut plot,
                BlockPos::new(center, lamp_y + 1, origin.z + 35 + 2 * i),
                [&format!("Q[{i}]"), "LSB del grupo", "", ""],
            );
        }
        sign(
            &mut plot,
            BlockPos::new(center, origin.y + 5, origin.z + 31),
            [
                "Arriba: A[8]",
                "0 = banco A",
                "1 = banco B",
                "32 luces al sur",
            ],
        );
    }
    assert!(world.to_be_ticked.is_empty());
    let data = PlotData {
        tps: Tps::Limited(100),
        world_send_rate: WorldSendRate::default(),
        chunk_data: plot.chunks.iter_mut().map(ChunkData::new).collect(),
        pending_ticks: Vec::new(),
    };
    assert!(!Path::new(path).exists(), "el plot de destino ya existe");
    data.save_to_file(path).unwrap();
}

fn main() {
    let mut args = env::args().skip(1);
    let path = args.next().expect("ruta .schem");
    let mode = args.next().unwrap();
    // Cambiar solo la cadencia de una copia. Las parcelas de juego se conservan.
    if mode == "ritmo" {
        use mchprs_save_data::plot_data::{PlotData, Tps};
        let dest = args.next().expect("parcela de destino");
        let rtps: u32 = args.next().expect("ticks por segundo").parse().unwrap();
        assert!(rtps > 0 && rtps <= 1_000_000_000);
        assert!(!Path::new(&dest).exists(), "el plot de destino ya existe");
        let mut data = PlotData::load_from_file(&path).expect("abrir parcela");
        data.tps = Tps::Limited(rtps);
        data.save_to_file(dest).expect("guardar copia");
        return;
    }
    if matches!(mode.as_str(), "lectura" | "lectura-rp" | "lectura-io") {
        use mchprs_save_data::plot_data::PlotData;
        let data = PlotData::load_from_file(&path).expect("abrir parcela");
        assert!(data.pending_ticks.is_empty());
        assert_eq!(data.chunk_data.len(), 1024);
        let mut inner = TestWorld::new(32, 24, 32);
        inner.chunks = data
            .chunk_data
            .into_iter()
            .enumerate()
            .map(|(i, c)| c.load((i / 32) as i32, (i % 32) as i32))
            .collect();
        let mut world = BenchWorld {
            inner,
            pending: HashMap::new(),
        };
        let mut coordinate = || args.next().unwrap().parse().unwrap();
        let offset = BlockPos::new(coordinate(), coordinate(), coordinate());
        let compiled = mode != "lectura";
        let mut rp = Compiler::default();
        if compiled {
            rp.compile(
                &world,
                (BlockPos::zero(), BlockPos::new(511, 383, 511)),
                CompilerOptions {
                    io_only: mode == "lectura-io",
                    ..Default::default()
                },
                Vec::new(),
                Default::default(),
            );
        }
        commands(&mut world, &mut rp, compiled, &path, offset);
        return;
    }
    let single = mode == "solo";
    let compiled = single || mode == "redpiler" || mode == "precarga-rp";
    let cb = load_schematic(Path::new(&path)).expect("leer Sponge");
    let [x, y, z] = [cb.size_x, cb.size_y, cb.size_z].map(|n| n as i32);
    let x = x + i32::from(single);
    let mut world = BenchWorld {
        inner: TestWorld::new((x + 15) / 16, (y + 15) / 16, (z + 15) / 16),
        pending: HashMap::new(),
    };
    let origin = BlockPos::zero();
    let end = BlockPos::new(x - 1, y - 1, z - 1);
    paste_clipboard(
        &mut world,
        &cb,
        BlockPos::new(i32::from(single), 0, 0),
        true,
    );
    if single {
        let output_height: i32 = args.next().unwrap().parse().unwrap();
        for bit in 0..8 {
            let z = 1 + 4 * bit;
            world.set_block(BlockPos::new(0, 4, z), Block::Stone);
            world.set_block(
                BlockPos::new(0, 5, z),
                Block::Lever {
                    face: mchprs_blocks::blocks::LeverFace::Floor,
                    facing: mchprs_blocks::BlockDirection::North,
                    powered: false,
                },
            );
        }
        for bit in 0..32 {
            world.set_block(
                BlockPos::new(0, output_height, 35 + 2 * bit),
                Block::RedstoneLamp { lit: false },
            );
        }
    }
    let mut rp = Compiler::default();
    // Equivalente a pegar con actualización antes de estabilizar.
    for yy in 0..y {
        for zz in 0..z {
            for xx in 0..x {
                let pos = BlockPos::new(xx, yy, zz);
                let block = world.get_block(pos);
                if !matches!(block, Block::Air) {
                    mchprs_redstone::update(block, &mut world, pos);
                }
            }
        }
    }
    for _ in 0..if mode == "parcela" || mode == "precarga-rp" {
        1800
    } else {
        256
    } {
        tick(&mut world);
    }
    // En precarga, aplicar primero los mandos de prueba y guardar sólo al final.
    let mut after = None;
    if let Some(destination) = args.next() {
        let mut coordinate = || args.next().unwrap().parse().unwrap();
        let offset = BlockPos::new(coordinate(), coordinate(), coordinate());
        if mode == "precarga" || mode == "precarga-rp" {
            after = Some((offset, destination));
        } else {
            snapshot(
                &world.inner,
                [x, y, z],
                offset,
                &destination,
                mode != "parcela",
            );
        }
    }
    if mode == "precarga-rp" {
        assert!(world.inner.to_be_ticked.is_empty());
    }
    if compiled {
        rp.compile(
            &world,
            (origin, end),
            CompilerOptions {
                update: mode == "precarga-rp",
                ..Default::default()
            },
            world.inner.to_be_ticked.clone(),
            Default::default(),
        );
    }
    commands(&mut world, &mut rp, compiled, &path, BlockPos::zero());
    if let Some((offset, destination)) = after {
        if compiled {
            rp.reset(&mut world, (origin, end));
            for _ in 0..1800 {
                tick(&mut world);
            }
        }
        snapshot(&world.inner, [x, y, z], offset, &destination, false);
    }
}

fn commands(
    world: &mut BenchWorld,
    rp: &mut Compiler,
    compiled: bool,
    path: &str,
    offset: BlockPos,
) {
    for (index, line) in io::stdin().lock().lines().enumerate() {
        let line = line.unwrap();
        let mut words = line.split_ascii_whitespace();
        let cmd = words.next().expect("comando de prueba");
        let mut number = || words.next().unwrap().parse::<i32>().unwrap();
        if cmd == "trace" {
            let base = offset + BlockPos::new(number(), number(), number());
            let ticks = number();
            for _ in 0..ticks {
                if compiled {
                    rp.tick();
                    rp.flush(world);
                } else {
                    tick(world);
                }
                let mut value = 0u32;
                for bit in 0..32 {
                    if power(world, BlockPos::new(base.x, base.y, base.z + 2 * bit)) {
                        value |= 1 << bit;
                    }
                }
                println!("{value:08X}");
            }
            continue;
        }
        if cmd == "tick" {
            let ticks = number();
            if compiled {
                rp.tickn(ticks as u64);
                rp.flush(world);
            } else {
                for _ in 0..ticks {
                    tick(world);
                }
            }
            continue;
        }
        let pos = offset + BlockPos::new(number(), number(), number());
        let expected = number() != 0;
        match cmd {
            "set" | "press" => {
                let block = world.get_block(pos);
                let valid = match cmd {
                    "press" => matches!(block, Block::StoneButton { .. }) && expected,
                    _ => matches!(block, Block::Lever { .. }),
                };
                assert!(valid, "{path}: {pos:?}");
                if power(world, pos) != expected {
                    if compiled {
                        rp.on_use_block(pos);
                        rp.flush(world);
                    } else {
                        mchprs_redstone::on_use(block, world, pos);
                    }
                }
            }
            "check" => assert_eq!(
                power(world, pos),
                expected,
                "{path}, {pos:?}, línea {}",
                index + 1
            ),
            "read" => println!("{}", u8::from(power(world, pos))),
            _ => panic!("comando desconocido: {cmd}"),
        }
    }
}
