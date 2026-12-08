; benchmark generated from python API
(set-info :status unknown)
(declare-fun gain () Int)
(assert
 (>= gain 1))
(assert
 (<= gain 1000))
(assert
 true)
(assert
 (let ((?x11 (* 15 gain)))
 (= ?x11 15)))
(assert
 (or (and (distinct (* 9 gain) 9) true) false (and (distinct (* 15 gain) 15) true)))
(check-sat)
