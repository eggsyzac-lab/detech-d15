// D15-01. All inputs synchronous, costs in microjoules per millisecond.
// Reset > tick > retain. Only this block is intended for synthesis.
module d15_admit (
    input  logic clk_i, rst_ni, tick_i, valid_i,
    input  logic [7:0] age_ms_i, N_i,
    input  logic signed [15:0] temp_dC_i,
    input  logic [15:0] B_i, H_i, Q_i, cap_uJ_i, base_uJ_i,
    input  logic [31:0] D_i,
    output logic [15:0] grant_o,
    output logic hold_o, reduce_o, fault_o, infeasible_o, over_o
);
    logic [2:0] cool_q, cool_d;
    logic hold_d;
    wire bad = !valid_i || age_ms_i > 8'd2 || B_i < H_i ||
               N_i == 8'd0 || cap_uJ_i == 16'd0 || cap_uJ_i > 16'd20000;
    wire [15:0] s = B_i >= H_i ? B_i - H_i : 16'd0;
    wire [23:0] capacity = {16'd0,N_i} * {8'd0,s};
    wire infeasible = D_i > {8'd0,capacity};
    wire over = base_uJ_i > cap_uJ_i;
    // The deadline bound on AI is the slack in the entire service window.
    wire [31:0] slack = infeasible ? 32'd0 : {8'd0,capacity} - D_i;
    // S-min(D,ceil(3*S/4)) = max(S-D,floor(S/4)). No 3*S product.
    wire [15:0] spare = D_i < {16'd0,s} ? s - D_i[15:0] : 16'd0;
    wire [15:0] quarter = s >> 2;
    wire [15:0] free_now = spare > quarter ? spare : quarter;
    wire [15:0] mem_max = slack < {16'd0,free_now} ? slack[15:0] : free_now;
    wire [15:0] room = over ? 16'd0 : cap_uJ_i - base_uJ_i;
    wire [15:0] energy_max = room >> 3;
    wire [15:0] optional_max = Q_i < energy_max ? Q_i : energy_max;
    wire [15:0] limit = optional_max < mem_max ? optional_max : mem_max;
    wire reduce_d = hold_d || over || infeasible;

    always_comb begin
        hold_d = hold_o;
        cool_d = 3'd0;
        if (bad || temp_dC_i >= 16'sd800)
            hold_d = 1'b1;
        else if (hold_o && temp_dC_i <= 16'sd750) begin
            if (cool_q == 3'd7)
                hold_d = 1'b0;
            else
                cool_d = cool_q + 3'd1;
        end
    end

    always_ff @(posedge clk_i) begin
        if (!rst_ni) begin
            grant_o <= 16'd0;
            cool_q <= 3'd0;
            hold_o <= 1'b1;
            reduce_o <= 1'b1;
            fault_o <= 1'b0;
            infeasible_o <= 1'b0;
            over_o <= 1'b0;
        end else if (tick_i) begin
            grant_o <= reduce_d ? 16'd0 : limit;
            cool_q <= cool_d;
            hold_o <= hold_d;
            reduce_o <= reduce_d;
            fault_o <= bad;
            infeasible_o <= !bad && infeasible;
            over_o <= !bad && over;
        end
    end
endmodule
