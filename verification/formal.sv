// One-step transaction bounds. No reset/reachability assumptions are needed.
// Inputs are arbitrary two-state values. Assertions apply after a sampled edge.
module d15_formal (
    input clk_i, rst_ni, tick_i, valid_i,
    input [7:0] age_ms_i, N_i,
    input signed [15:0] temp_dC_i,
    input [15:0] B_i,H_i,Q_i,cap_uJ_i,base_uJ_i,
    input [31:0] D_i
);
    wire [15:0] grant_o;
    wire hold_o, reduce_o, fault_o, infeasible_o, over_o;
    d15_admit dut (.*);
    reg sampled = 0;
    reg reset, accepted, bad;
    reg [15:0] q, cap, base, usable;
    reg [31:0] d;
    // Capture the full product on the same edge as the design. This lets
    // Yosys share one multiplier instead of bit-blasting two equivalent ones.
    wire [15:0] service = B_i >= H_i ? B_i - H_i : 16'd0;
    reg [23:0] capacity;
    always @(posedge clk_i) begin
        sampled <= 1;
        reset <= !rst_ni;
        accepted <= rst_ni && tick_i;
        bad <= !valid_i || age_ms_i > 2 || H_i > B_i || N_i == 0 ||
               cap_uJ_i == 0 || cap_uJ_i > 20000;
        q <= Q_i;
        cap <= cap_uJ_i;
        base <= base_uJ_i;
        usable <= service;
        d <= D_i;
        capacity <= {16'd0,N_i} * {8'd0,service};
    end
    wire [19:0] total = {4'd0,base} + {1'd0,grant_o,3'd0};
    always @* if (sampled) begin
        if (reset) assert ({grant_o,hold_o,reduce_o,fault_o,infeasible_o,over_o}
                           == {16'd0,5'b11000});
        if (accepted) begin
            assert (fault_o == bad);
            assert (reduce_o == (hold_o || infeasible_o || over_o || fault_o));
            if (hold_o || infeasible_o || over_o || fault_o) assert (!grant_o);
            if (bad) assert (hold_o && !infeasible_o && !over_o);
            else begin
                assert (grant_o <= q && grant_o <= usable);
                assert (over_o == (base > cap));
                if (base <= cap) assert (total <= {4'd0,cap});
                assert (infeasible_o == (d > {8'd0,capacity}));
                if (d <= {8'd0,capacity})
                    assert ({16'd0,grant_o} <= {8'd0,capacity} - d);
            end
        end
    end
endmodule
