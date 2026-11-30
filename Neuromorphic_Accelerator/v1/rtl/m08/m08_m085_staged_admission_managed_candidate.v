// Separate fixed-aperture integration candidate. Actual bus address not yet verified.
// Timing-closure candidate; original native source snapshot remains immutable.
// Separate SOURCE ONLY retained managed ABI v1.2; no physical seal or IPI metadata.
`timescale 1ns/1ps
// M08.5 SYNTHESIZABLE SOURCE-ONLY AXI4-Lite + CSR + original signed16 LIF.
// This top routes load/dispatch/save commands ONLY from its versioned
// AXI-Lite work register window (0x24...0x34); there are NO external page,
// compute or arbitrary DDR address request pins. The original signed16 LIF,
// one 64-word bank and 7-slot AXI4 DMA source engine are unchanged. External
// kernel owner, physical PS port, driver, protected firmware and real drain
// are NOT implemented. AWPROT/WSTRB is NOT privilege authentication.
// No Vivado PS/HPM0/HP0, IRQ, DMA-API, IOMMU, or KV260 is connected.
// Only base + transport-slot*256 drives AXI DDR addresses, never caller DDR.
// STOP and partial AXI-Lite writes immediately embargo new page/compute.
// A still-outstanding AXI transaction after timeout needs real isolation;
// this source top may NOT authorize memory freeing or physical reprogramming.
module m08_m085_staged_admission_managed_candidate #(
    parameter integer GUARD_WAIT_CYCLES=4096,
    parameter integer AXI_STALL_CYCLES=128,
    parameter integer HOST_WAIT_CYCLES=128,
    parameter integer WORK_TIMEOUT_CYCLES=8192,
    parameter integer ENABLE_RETAINED_SOURCE=0,
    parameter [63:0] POOL_BUS_BASE=64'd0
)(
    input wire clk,
    input wire resetn,
    input wire retention_resetn,
    output wire retained_busy, retained_closed, retained_fault,
    output wire source_observer_quiet, source_observer_fault,
    output wire [159:0] source_observer_counts,
    output wire done,
    output wire error,
    output wire busy,
    output wire poisoned,
    output wire completed_save,
    output wire [2:0] bank_phase,
    output wire bank_dirty,
    output wire bank_valid,
    output wire [31:0] bank_logical,
    output wire [8:0] bank_loaded_bytes,
    output wire [31:0] axi_bytes_completed_in_simulation,
    output wire dispatch_accept,
    output wire [0:0] m_axi_awid,
    output wire [48:0] m_axi_awaddr,
    output wire [7:0] m_axi_awlen,
    output wire [2:0] m_axi_awsize,
    output wire [1:0] m_axi_awburst,
    output wire m_axi_awlock,
    output wire [3:0] m_axi_awcache,
    output wire [2:0] m_axi_awprot,
    output wire [3:0] m_axi_awqos,
    output wire m_axi_awvalid,
    input wire m_axi_awready,
    output wire [127:0] m_axi_wdata,
    output wire [15:0] m_axi_wstrb,
    output wire m_axi_wlast,
    output wire m_axi_wvalid,
    input wire m_axi_wready,
    input wire [0:0] m_axi_bid,
    input wire [1:0] m_axi_bresp,
    input wire m_axi_bvalid,
    output wire m_axi_bready,
    output wire [0:0] m_axi_arid,
    output wire [48:0] m_axi_araddr,
    output wire [7:0] m_axi_arlen,
    output wire [2:0] m_axi_arsize,
    output wire [1:0] m_axi_arburst,
    output wire m_axi_arlock,
    output wire [3:0] m_axi_arcache,
    output wire [2:0] m_axi_arprot,
    output wire [3:0] m_axi_arqos,
    output wire m_axi_arvalid,
    input wire m_axi_arready,
    input wire [0:0] m_axi_rid,
    input wire [127:0] m_axi_rdata,
    input wire [1:0] m_axi_rresp,
    input wire m_axi_rlast,
    input wire m_axi_rvalid,
    output wire m_axi_rready,
    output wire [31:0] neural_completed_neurons,
    output wire [31:0] neural_completed_pages,
    output wire [31:0] neural_synaptic_events,
    // PS HPM0 -> future SmartConnect width conversion -> THIS AXI-Lite port.
    input wire [11:0] s_axi_awaddr,
    input wire [2:0] s_axi_awprot,
    input wire s_axi_awvalid,
    output wire s_axi_awready,
    input wire [31:0] s_axi_wdata,
    input wire [3:0] s_axi_wstrb,
    input wire s_axi_wvalid,
    output wire s_axi_wready,
    output wire [1:0] s_axi_bresp,
    output wire s_axi_bvalid,
    input wire s_axi_bready,
    input wire [11:0] s_axi_araddr,
    input wire [2:0] s_axi_arprot,
    input wire s_axi_arvalid,
    output wire s_axi_arready,
    output wire [31:0] s_axi_rdata,
    output wire [1:0] s_axi_rresp,
    output wire s_axi_rvalid,
    input wire s_axi_rready,
    input wire csr_trusted,
    input wire driver_bound_verified,
    input wire control_route_verified,
    input wire interconnect_drain_ack,
    output wire drain_request,
    output wire stop_new_requests,
    output wire work_busy,
    output wire work_fault,
    output wire [31:0] work_completed_commands,
    output wire lease_granted,
    output wire lease_sealed,
    output wire lease_poisoned,
    output wire [31:0] active_generation,
    output wire [63:0] admitted_begin,
    output wire [63:0] admitted_end
);
    wire lease_active,neural_poisoned;
    wire control_admit;
    wire request,request_save,dispatch_req;
    wire [31:0] request_page,request_tick,dispatch_logical;
    // Separate cold initialization from operational reset. The session
    // history must survive a local reset; no regrant without cold recovery.
    reg session_seen, run_seen, reset_seen;
    wire raw_stop;
    wire retained_reset_event=(session_seen || active_generation!=0) && !resetn;
    always @(posedge clk) begin
        if(!retention_resetn) begin session_seen<=0; run_seen<=0; reset_seen<=0; end
        else begin
            if(active_generation!=0) session_seen<=1;
            if(lease_granted) run_seen<=1;
            if(retained_reset_event) reset_seen<=1;
        end
    end
    wire retained_stop=run_seen && raw_stop;
    wire retained_owner=csr_trusted && driver_bound_verified &&
                        control_route_verified && !work_fault && !lease_poisoned &&
                        !reset_seen && !source_observer_fault;
    // Only a synthetic initial empty-bus claim is accepted for source
    // tests. No post-grant ACK, including a forged fresh pulse, can seal.
    wire initial_only_ack=interconnect_drain_ack && !session_seen &&
                          active_generation==0 && !reset_seen &&
                          !m_axi_bvalid && !m_axi_rvalid && !source_observer_fault;
    assign lease_active=control_admit;
    // No compute dispatch or memory request may escape a revoked,
    // ungranted or sealed lease. Poison on an unauthorized attempt.
    wire unauthorized_request=(request || dispatch_req) && !lease_active;
    wire restricted_request=request && lease_active && !lease_poisoned;
    wire restricted_dispatch=dispatch_req && lease_active && !lease_poisoned;
    wire [63:0] page_dma_address =
        admitted_begin+({32'd0,request_page}<<8);
    wire transport_idle_now= !retained_busy && source_observer_quiet && !source_observer_fault && !busy && !request && !dispatch_req &&
        !m_axi_awvalid && !m_axi_arvalid && !m_axi_wvalid &&
        !m_axi_bready && !m_axi_rready;
    wire bank_clean_idle_now=(bank_phase==3'd0 || bank_phase==3'd2) &&
        !bank_dirty && !request && !dispatch_req;
    // CSR idle is a registered observation, not combinational feedback
    // from a request whose own admission depends on this observation.
    // Before the single grant, no page/dispatch can exist; the live
    // orphan-response veto above remains independent of this register.
    // After grant the initial ACK is permanently denied: these delayed
    // diagnostic samples cannot authorize release or new work.
    reg transport_idle, bank_clean_idle;
    always @(posedge clk) begin
        if(!resetn) begin transport_idle<=0; bank_clean_idle<=0; end
        else begin transport_idle<=transport_idle_now; bank_clean_idle<=bank_clean_idle_now; end
    end
    m08_m085_retained_axil_control #(
        .ENABLE_WORK_COMMANDS(1),
        .WORK_TIMEOUT_CYCLES(WORK_TIMEOUT_CYCLES)
    ) control_plane (
        .clk(clk),.resetn(resetn),
        .s_axi_awaddr(s_axi_awaddr),.s_axi_awprot(s_axi_awprot),
        .s_axi_awvalid(s_axi_awvalid),.s_axi_awready(s_axi_awready),
        .s_axi_wdata(s_axi_wdata),.s_axi_wstrb(s_axi_wstrb),
        .s_axi_wvalid(s_axi_wvalid),.s_axi_wready(s_axi_wready),
        .s_axi_bresp(s_axi_bresp),.s_axi_bvalid(s_axi_bvalid),
        .s_axi_bready(s_axi_bready),
        .s_axi_araddr(s_axi_araddr),.s_axi_arprot(s_axi_arprot),
        .s_axi_arvalid(s_axi_arvalid),.s_axi_arready(s_axi_arready),
        .s_axi_rdata(s_axi_rdata),.s_axi_rresp(s_axi_rresp),
        .s_axi_rvalid(s_axi_rvalid),.s_axi_rready(s_axi_rready),
        .csr_trusted(csr_trusted && ENABLE_RETAINED_SOURCE==1 && !reset_seen),
        .driver_bound_verified(driver_bound_verified),
        .control_route_verified(control_route_verified),
        .interconnect_drain_ack(initial_only_ack),
        .transport_idle(transport_idle),
        .bank_clean_idle(bank_clean_idle),
        .admit_work(control_admit),
        .stop_new_requests(stop_new_requests),.raw_stop(raw_stop),
        .drain_request(drain_request),
        .lease_granted(lease_granted),.lease_sealed(lease_sealed),
        .lease_poisoned(lease_poisoned),.active_generation(active_generation),
        .admitted_begin(admitted_begin),.admitted_end(admitted_end),
        .neural_done(done),.neural_completed_save(completed_save),
        .neural_busy(busy),.neural_poisoned(neural_poisoned),
        .neural_bank_valid(bank_valid),.neural_bank_dirty(bank_dirty),
        .neural_bank_phase(bank_phase),.neural_bank_logical(bank_logical),
        .work_page_req(request),.work_page_save(request_save),
        .work_page_slot(request_page),.work_page_tick(request_tick),
        .work_dispatch_req(dispatch_req),.work_dispatch_logical(dispatch_logical),
        .work_busy(work_busy),.work_fault(work_fault),
        .work_completed_commands(work_completed_commands)
    );
    m08_m085_staged_admission_neural_shell #(
        .WINDOW_BEGIN(64'd0),.WINDOW_END(64'd0),
        .GUARD_WAIT_CYCLES(GUARD_WAIT_CYCLES),
        .AXI_STALL_CYCLES(AXI_STALL_CYCLES),
        .HOST_WAIT_CYCLES(HOST_WAIT_CYCLES),
        .USE_RUNTIME_WINDOW(1),.ENABLE_RETAINED_SOURCE(ENABLE_RETAINED_SOURCE),.POOL_BUS_BASE(POOL_BUS_BASE)
    ) neural(
        .clk(clk),
        .resetn(resetn),
        .retention_resetn(retention_resetn),.retained_stop(retained_stop),
        .retained_owner(retained_owner),.retained_reset_event(retained_reset_event),
        .retained_busy(retained_busy),.retained_closed(retained_closed),
        .retained_fault(retained_fault),
        .request(restricted_request),
        .request_save(request_save),
        .request_page(request_page),
        .request_tick(request_tick),
        .done(done),
        .error(error),
        .busy(busy),
        .poisoned(neural_poisoned),
        .completed_save(completed_save),
        .bank_phase(bank_phase),
        .bank_dirty(bank_dirty),
        .bank_valid(bank_valid),
        .bank_logical(bank_logical),
        .bank_loaded_bytes(bank_loaded_bytes),
        .axi_bytes_completed_in_simulation(axi_bytes_completed_in_simulation),
        .dispatch_req(restricted_dispatch),
        .dispatch_logical(dispatch_logical),
        .dispatch_accept(dispatch_accept),
        .m_axi_awid(m_axi_awid),
        .m_axi_awaddr(m_axi_awaddr),
        .m_axi_awlen(m_axi_awlen),
        .m_axi_awsize(m_axi_awsize),
        .m_axi_awburst(m_axi_awburst),
        .m_axi_awlock(m_axi_awlock),
        .m_axi_awcache(m_axi_awcache),
        .m_axi_awprot(m_axi_awprot),
        .m_axi_awqos(m_axi_awqos),
        .m_axi_awvalid(m_axi_awvalid),
        .m_axi_awready(m_axi_awready),
        .m_axi_wdata(m_axi_wdata),
        .m_axi_wstrb(m_axi_wstrb),
        .m_axi_wlast(m_axi_wlast),
        .m_axi_wvalid(m_axi_wvalid),
        .m_axi_wready(m_axi_wready),
        .m_axi_bid(m_axi_bid),
        .m_axi_bresp(m_axi_bresp),
        .m_axi_bvalid(m_axi_bvalid),
        .m_axi_bready(m_axi_bready),
        .m_axi_arid(m_axi_arid),
        .m_axi_araddr(m_axi_araddr),
        .m_axi_arlen(m_axi_arlen),
        .m_axi_arsize(m_axi_arsize),
        .m_axi_arburst(m_axi_arburst),
        .m_axi_arlock(m_axi_arlock),
        .m_axi_arcache(m_axi_arcache),
        .m_axi_arprot(m_axi_arprot),
        .m_axi_arqos(m_axi_arqos),
        .m_axi_arvalid(m_axi_arvalid),
        .m_axi_arready(m_axi_arready),
        .m_axi_rid(m_axi_rid),
        .m_axi_rdata(m_axi_rdata),
        .m_axi_rresp(m_axi_rresp),
        .m_axi_rlast(m_axi_rlast),
        .m_axi_rvalid(m_axi_rvalid),
        .m_axi_rready(m_axi_rready),
        .neural_completed_neurons(neural_completed_neurons),
        .neural_completed_pages(neural_completed_pages),
        .neural_synaptic_events(neural_synaptic_events),
        .owner_lease_active(lease_active && !lease_poisoned),
        .runtime_window_begin(admitted_begin),
        .runtime_window_end(admitted_end),
        .session_poison(lease_poisoned || unauthorized_request),
        .request_addr(page_dma_address)
    );
    m08_m085_axi_retained_observer source_observer(
        .clk(clk),.retention_resetn(retention_resetn),.local_reset(retained_reset_event),
        .awvalid(m_axi_awvalid),.awready(m_axi_awready),
        .wvalid(m_axi_wvalid),.wready(m_axi_wready),
        .bvalid(m_axi_bvalid),.bready(m_axi_bready),
        .arvalid(m_axi_arvalid),.arready(m_axi_arready),
        .rvalid(m_axi_rvalid),.rready(m_axi_rready),
        .aw_payload({m_axi_awid,m_axi_awaddr,m_axi_awlen,m_axi_awsize,
                     m_axi_awburst,m_axi_awlock,m_axi_awcache,m_axi_awprot,m_axi_awqos}),
        .ar_payload({m_axi_arid,m_axi_araddr,m_axi_arlen,m_axi_arsize,
                     m_axi_arburst,m_axi_arlock,m_axi_arcache,m_axi_arprot,m_axi_arqos}),
        .w_payload({m_axi_wdata,m_axi_wstrb,m_axi_wlast}),
        .b_payload({m_axi_bid,m_axi_bresp}),
        .r_payload({m_axi_rid,m_axi_rdata,m_axi_rresp,m_axi_rlast}),
        .aw_open(),.w_beats(),.r_remaining(),.fault(source_observer_fault),
        .quiet(source_observer_quiet),.counts(source_observer_counts)
    );
    assign poisoned=neural_poisoned || lease_poisoned || unauthorized_request ||
                    retained_fault || source_observer_fault || reset_seen;
endmodule
